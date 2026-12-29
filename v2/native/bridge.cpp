// Proses privat. Satu thread memegang semua objek EDSDK.
#define NOMINMAX
#include <windows.h>
#include <wincrypt.h>
#include <winrt/Windows.Data.Json.h>
#include <EDSDK.h>
#include <filesystem>
#include <iostream>
#include <string>
#include <regex>
#include <algorithm>
using namespace std;
namespace fs=std::filesystem;
using winrt::Windows::Data::Json::JsonObject;
struct Ref {
 EdsBaseRef ptr=nullptr;
 ~Ref(){if(ptr) EdsRelease(ptr);}
};
static EdsCameraRef camera=nullptr;
static EdsUInt32 oldOutput,oldSave,oldMode;
static bool opened=false,live=false,lost=false,changed=false;
static string stream,session,cap;
static fs::path root;
static ULONGLONG deadline;
static void emit(const string& s){cout<<"{\"v\":1,"<<s<<"}"<<endl;}
static string ids(){return "\"sessionId\":\""+session+"\",\"captureId\":\""+cap+"\"";}
static void fail(string why){
 if(!cap.empty())emit("\"type\":\"failed\","+ids()+",\"error\":\""+why+"\"");
 cap.clear();lost=true;
}
static bool writeProperty(EdsPropertyID k,EdsUInt32 x){return !EdsSetPropertyData(camera,k,0,sizeof x,&x);}
static bool getProp(EdsPropertyID k,EdsUInt32& x){return !EdsGetPropertyData(camera,k,0,sizeof x,&x);}
static EdsError EDSCALLBACK stateEvent(EdsStateEvent e,EdsUInt32, EdsVoid*){
 if(e==kEdsStateEvent_Shutdown)fail("DISCONNECTED");
 if(e==kEdsStateEvent_WillSoonShutDown)EdsSendCommand(camera,kEdsCameraCommand_ExtendShutDownTimer,0);
 if(e==kEdsStateEvent_CaptureError)fail("AF_FAILED");
 return EDS_ERR_OK;
}
static EdsError EDSCALLBACK transfer(EdsObjectEvent e,EdsBaseRef obj,EdsVoid*){
 Ref owner{obj};
 if(e!=kEdsObjectEvent_DirItemRequestTransfer||!obj)return EDS_ERR_OK;
 auto item=(EdsDirectoryItemRef)obj;
 EdsDirectoryItemInfo info{};
 if(cap.empty()||EdsGetDirectoryItemInfo(item,&info)||info.size>64000000||!info.size){
  EdsDownloadCancel(item);fail("STALE_SESSION");return EDS_ERR_OK;
 }
 string ext=fs::path(info.szFileName).extension().string();
 if(_stricmp(ext.c_str(),".jpg")&&_stricmp(ext.c_str(),".jpeg")){
  EdsDownloadCancel(item);return EDS_ERR_OK; // RAW+JPEG: tunggu JPEG
 }
 EdsStreamRef buf=nullptr;
 auto err=EdsCreateMemoryStream(info.size,&buf);Ref release{buf};
 if(!err)err=EdsDownload(item,info.size,buf);
 if(err){EdsDownloadCancel(item);fail("DISCONNECTED");return EDS_ERR_OK;}
 void *data=nullptr;
 if(EdsDownloadComplete(item)||EdsGetPointer(buf,&data)||!data){fail("INVALID_JPEG");return EDS_ERR_OK;}
 auto tmp=root/(cap+".part"),dst=root/(cap+".jpg");
 HANDLE file=CreateFileW(tmp.c_str(),GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
 DWORD done=0;
 bool ok=file!=INVALID_HANDLE_VALUE&&WriteFile(file,data,(DWORD)info.size,&done,nullptr)&&done==info.size&&FlushFileBuffers(file);
 if(file!=INVALID_HANDLE_VALUE)CloseHandle(file);
 if(ok&&MoveFileExW(tmp.c_str(),dst.c_str(),MOVEFILE_WRITE_THROUGH)){
  emit("\"type\":\"downloaded\","+ids()+",\"fileToken\":\""+cap+".jpg\",\"bytes\":"+to_string(done));
  cap.clear();
 }else fail("WRITE_FAILED");
 return EDS_ERR_OK;
}
static void frame(){
 EdsStreamRef buf=nullptr;EdsEvfImageRef image=nullptr;
 if(EdsCreateMemoryStream(0,&buf))return;
 Ref b{buf};
 if(EdsCreateEvfImageRef(buf,&image))return;
 Ref i{image};
 if(EdsDownloadEvfImage(camera,image))return;
 EdsUInt64 n=0;void* ptr=nullptr;
 if(EdsGetLength(buf,&n)||!n||n>2500000||EdsGetPointer(buf,&ptr))return;
 DWORD len=0;DWORD flags=CRYPT_STRING_BASE64|CRYPT_STRING_NOCRLF;
 CryptBinaryToStringA((BYTE*)ptr,(DWORD)n,flags,nullptr,&len);
 string jpeg(len,'\0');
 if(!CryptBinaryToStringA((BYTE*)ptr,(DWORD)n,flags,jpeg.data(),&len))return;
 jpeg.resize(len);static unsigned long long seq=0;
 emit("\"type\":\"frame\",\"streamId\":\""+stream+"\",\"seq\":"+to_string(++seq)+",\"jpegBase64\":\""+jpeg+"\"");
}
static bool connectCamera(){
 if(!camera||opened||EdsOpenSession(camera))return false;
 opened=true;
 if(EdsSetObjectEventHandler(camera,kEdsObjectEvent_All,transfer,nullptr)||
 EdsSetCameraStateEventHandler(camera,kEdsStateEvent_All,stateEvent,nullptr)||
 !getProp(kEdsPropID_SaveTo,oldSave)||!getProp(kEdsPropID_Evf_OutputDevice,oldOutput)||!getProp(kEdsPropID_Evf_Mode,oldMode))return false;
 changed=true;
 EdsCapacity capacity{0x7fffffff,4096,1};
 return writeProperty(kEdsPropID_SaveTo,kEdsSaveTo_Host)&&!EdsSetCapacity(camera,capacity);
}
static string id(JsonObject const& q,wchar_t const* key){
 auto s=winrt::to_string(q.GetNamedString(key));
 if(!regex_match(s,regex("[0-9a-f-]{36}")))throw invalid_argument("id");
 return s;
}
static bool command(const string& line){
 auto q=JsonObject::Parse(winrt::to_hstring(line));
 string req=id(q,L"requestId"),op=winrt::to_string(q.GetNamedString(L"op"));
 bool ok=false;string extra,why="BUSY";
 if(q.GetNamedNumber(L"v")!=1)why="UNSUPPORTED";
 else if(op=="probe"){
  ok=true;extra=camera?",\"devices\":[{\"id\":\"0\",\"model\":\"Canon EOS (USB)\"}]":",\"devices\":[]";
 }else if(op=="connect")ok=connectCamera();
 else if(op=="live.start"&&opened){
  stream=req;ok=live=writeProperty(kEdsPropID_Evf_Mode,1)&&writeProperty(kEdsPropID_Evf_OutputDevice,oldOutput|kEdsEvfOutputDevice_PC);
 }else if(op=="live.stop"&&opened){live=false;ok=writeProperty(kEdsPropID_Evf_OutputDevice,oldOutput);}
 else if(op=="capture"&&live&&cap.empty()){
  session=id(q,L"sessionId");cap=id(q,L"captureId");deadline=GetTickCount64()+14000;
  ok=!EdsSendCommand(camera,kEdsCameraCommand_PressShutterButton,kEdsCameraCommand_ShutterButton_Completely);
  EdsSendCommand(camera,kEdsCameraCommand_PressShutterButton,kEdsCameraCommand_ShutterButton_OFF);
  if(!ok){cap.clear();why="AF_FAILED";lost=true;}
 }else if(op=="cancel"&&cap==id(q,L"captureId")&&session==id(q,L"sessionId"))ok=true;
 else if(op=="close")ok=true;
 emit("\"type\":\"reply\",\"requestId\":\""+req+"\",\"ok\":"+(ok?"true"+extra:"false,\"error\":\""+why+"\""));
 if(op=="cancel"&&ok)fail("CANCELLED");
 return op!="close";
}
int wmain(int argc,wchar_t** argv){
 if(argc!=2)return 2;
 SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_APPLICATION_DIR|LOAD_LIBRARY_SEARCH_SYSTEM32);
 winrt::init_apartment(winrt::apartment_type::single_threaded);
 root=argv[1];
 if(EdsInitializeSDK())return 3;
 EdsCameraListRef list=nullptr;
 if(!EdsGetCameraList(&list)){
  EdsUInt32 count=0;
  if(!EdsGetChildCount(list,&count)&&count==1)EdsGetChildAtIndex(list,0,&camera);
  EdsRelease(list);
 }
 auto in=GetStdHandle(STD_INPUT_HANDLE);ULONGLONG next=0;
 try{
  while(!lost){
   MSG msg;while(PeekMessage(&msg,nullptr,0,0,PM_REMOVE)){TranslateMessage(&msg);DispatchMessage(&msg);}
   EdsGetEvent();
   DWORD bytes=0;if(!PeekNamedPipe(in,nullptr,0,nullptr,&bytes,nullptr))break;
   if(bytes){
    string line;if(!getline(cin,line)||line.size()>4096||!command(line))break;
   }
   auto now=GetTickCount64();
   if(!cap.empty()&&now>deadline)fail("TIMEOUT");
   if(live&&cap.empty()&&!lost&&now>=next){frame();next=now+120;}
   Sleep(8);
  }
 }catch(...){fail("INTERNAL");}
 if(!cap.empty())fail("CANCELLED");
 if(changed){writeProperty(kEdsPropID_Evf_OutputDevice,oldOutput);writeProperty(kEdsPropID_Evf_Mode,oldMode);writeProperty(kEdsPropID_SaveTo,oldSave);}
 if(opened)EdsCloseSession(camera);
 if(camera)EdsRelease(camera);
 EdsTerminateSDK();return 0;
}
