const { app, BrowserWindow, dialog, ipcMain, shell } = require("electron");
const fs = require("node:fs"),
  path = require("node:path"),
  os = require("node:os"),
  { spawn } = require("node:child_process"),
  readline = require("node:readline");
const smoke = process.argv.includes("--smoke");
if (smoke)
  app.setPath("userData", fs.mkdtempSync(path.join(os.tmpdir(), "TJ smoke ")));
app.setAppUserModelId("id.tj.studio");
if (!app.requestSingleInstanceLock()) app.quit();
let control,
  watcher,
  dirty = true,
  scanAt = 0,
  lastScan;
let child, win, recent, project, output, pending;
function rpc(op, a = {}) {
  if (pending || !child || child.exitCode !== null)
    throw Error("Worker tidak tersedia. Buka ulang aplikasi.");
  return new Promise((resolve, reject) => {
    pending = { resolve, reject };
    child.stdin.write(JSON.stringify({ op, a }) + "\n");
  });
}
async function folder(title) {
  return (
    await dialog.showOpenDialog(win, {
      title,
      properties: ["openDirectory", "createDirectory"],
    })
  ).filePaths[0];
}
async function run(event, op, args = {}) {
  if (
    event.senderFrame !== win.webContents.mainFrame ||
    !args ||
    typeof args !== "object" ||
    Array.isArray(args) ||
    typeof op !== "string" ||
    !Object.hasOwn(require("./ops.json"), op) ||
    JSON.stringify(args).length > 100000
  )
    throw Error("Perintah ditolak");
  const a = { ...args };
  delete a.control;
  if (op === "cancelExport" || op === "progress") {
    if (!control) return 0;
    if (op === "cancelExport") {
      fs.writeFileSync(path.join(control, "cancel"), "1");
      return true;
    }
    try {
      return Number(fs.readFileSync(path.join(control, "progress"), "utf8"));
    } catch {
      return 0;
    }
  }
  delete a.file;
  delete a.source;
  delete a.consent;
  delete a.folder;
  if (op === "importLayout" || op === "importArt") {
    const extensions =
      op === "importArt" ? ["pdf", "jpg", "jpeg", "png"] : ["zip"];
    a.file = (
      await dialog.showOpenDialog(win, {
        properties: ["openFile"],
        filters: [{ name: "Template", extensions }],
      })
    ).filePaths[0];
    if (!a.file) return;
  }
  if (op === "exportLayout") {
    a.file = (
      await dialog.showSaveDialog(win, { defaultPath: "Template.zip" })
    ).filePath;
    if (!a.file) return;
  }
  if (op === "info")
    return {
      ...(await rpc(op)),
      recent: recent && { ...recent.summary, location: recent.root },
    };
  if (op === "importSdk") {
    const { filePaths } = await dialog.showOpenDialog(win, {
      title: "Impor paket Canon EDSDK resmi Windows",
      properties: ["openFile"],
      filters: [{ name: "Paket SDK (.zip)", extensions: ["zip"] }],
    });
    if (!filePaths[0]) return;
    return rpc("importSdk", { file: filePaths[0] });
  }
  if (op === "runtimeFolder") {
    const base = app.isPackaged
      ? path.join(process.resourcesPath, "worker")
      : path.join(__dirname, ".venv", "Scripts");
    const folder = path.join(base, "canon", "runtime");
    fs.mkdirSync(folder, { recursive: true });
    const reason = await shell.openPath(folder);
    if (reason) throw Error("Folder runtime tidak dapat dibuka.");
    return true;
  }
  if (op === "show") return shell.openPath(output || project);
  if (op === "resume") {
    op = "open";
    a.folder = recent?.root;
    if (!a.folder) return;
  } else if (op === "restore") {
    a.source = await folder("Pilih cadangan");
    if (!a.source) return;
  }
  if (op === "reviewChanges") {
    a.file = (
      await dialog.showOpenDialog(win, {
        properties: ["openFile"],
        filters: [{ name: "Koreksi Massal", extensions: ["xlsx"] }],
      })
    ).filePaths[0];
    if (!a.file) return;
  }
  if (op === "issues" || op === "recap" || op === "sheet") {
    a.file = (
      await dialog.showSaveDialog(win, {
        defaultPath:
          op === "issues"
            ? "Konflik.xlsx"
            : op === "sheet"
              ? "Koreksi.xlsx"
              : "Rekap.xlsx",
      })
    ).filePath;
    if (!a.file) return;
  }
  if (op === "manual" || op === "inspect") {
    a.file = (
      await dialog.showOpenDialog(win, {
        properties: ["openFile"],
        filters: [
          {
            name: op === "manual" ? "Foto" : "Data kru",
            extensions:
              op === "manual" ? ["jpg", "jpeg", "png"] : ["xlsx", "csv"],
          },
        ],
      })
    ).filePaths[0];
    if (!a.file) return;
  }
  if (
    [
      "create",
      "restore",
      "production",
      "watch",
      "backup",
      "export",
      "originals",
    ].includes(op) ||
    (op === "open" && !a.folder) ||
    (op === "inspect" && a.merge)
  ) {
    a.folder = await folder(
      {
        create: "Lokasi proyek baru",
        production: "Pilih lokasi proyek kamera asli",
        watch: "Folder masuk EOS Utility",
        inspect: "Folder sumber foto",
        open: "Buka folder proyek",
      }[op] || "Folder tujuan",
    );
    if (!a.folder) return;
  }
  if (op === "unwatch") op = "watch";
  if (op === "format" || op === "corrections") {
    if (
      op === "format" &&
      !/^(Master-Karyawan|Photo-Merge)\.(xlsx|csv)$/.test(a.format)
    )
      throw Error("Format tidak valid");
    a.file = (
      await dialog.showSaveDialog(win, {
        defaultPath: a.format || "Koreksi.csv",
      })
    ).filePath;
    if (!a.file) return;
  }
  if (op === "scan") {
    if (!dirty && lastScan && !lastScan.pending && Date.now() - scanAt < 2000)
      return lastScan;
    dirty = false;
    scanAt = Date.now();
  }
  let data;
  if (op === "export") {
    if (control) throw Error("Ekspor sedang berjalan");
    control = fs.mkdtempSync(path.join(os.tmpdir(), "TJ-export-"));
    try {
      data = await rpc(op, { ...a, control });
    } finally {
      const dir = control;
      control = undefined;
      fs.rmSync(dir, { recursive: true, force: true });
    }
  } else data = await rpc(op, a);
  if (op === "open" && data?.migration) {
    const { count, photos, dest, mb } = data.migration;
    const answer = await dialog.showMessageBox(win, {
      type: "question",
      buttons: ["Batal", "Buat salinan"],
      defaultId: 0,
      cancelId: 0,
      message: "Migrasi proyek v2.4 atau v2.5",
      detail: `${count} kru • ${photos} foto • perlu sekitar ${mb} MB\nSalinan kerja: ${dest}\nCadangan disimpan di samping proyek asli.`,
    });
    if (answer.response !== 1) return;
    data = await rpc(op, { ...a, consent: true });
  }
  if (op === "scan") lastScan = data;
  if (
    ["watch", "connect", "open", "restore", "create", "production"].includes(op)
  ) {
    watcher?.close();
    watcher = undefined;
    lastScan = undefined;
    if (op === "watch" && a.folder) {
      try {
        watcher = fs.watch(a.folder, () => {
          dirty = true;
        });
        watcher.on("error", () => {
          dirty = true;
        });
      } catch {
        dirty = true;
      }
    }
  }
  if (data?.root) {
    project = data.root;
    data.location = project;
    output = undefined;
    delete data.root;
  }
  if (["backup", "export", "originals"].includes(op)) output = a.folder;
  if (data?.state) dirty = true;
  if (data?.state) {
    const s = data.state,
      done = s.crew.filter((c) => c[2]).length;
    recent = {
      root: project,
      summary: {
        name: s.name,
        sim: s.sim,
        saved: s.saved,
        done,
        left: s.crew.length - done,
      },
    };
    fs.writeFileSync(
      path.join(app.getPath("userData"), "last.json"),
      JSON.stringify(recent),
    );
  }
  return data ?? true;
}
app
  .whenReady()
  .then(async () => {
    const base = path.join(process.resourcesPath, "worker");
    const exe = app.isPackaged
      ? path.join(base, "worker.exe")
      : path.join(
          __dirname,
          ".venv",
          process.platform === "win32" ? "Scripts/python.exe" : "bin/python",
        );
    child = spawn(
      exe,
      app.isPackaged ? [] : [path.join(__dirname, "studio.py")],
      {
        cwd: app.isPackaged ? base : __dirname,
        windowsHide: true,
        stdio: ["pipe", "pipe", "inherit"],
      },
    );
    child.on("error", () => app.exit(3));
    child.on("exit", () => {
      pending?.reject(Error("Worker terhenti"));
      pending = null;
    });
    readline.createInterface({ input: child.stdout }).on("line", (line) => {
      const p = pending;
      pending = null;
      if (!p) return;
      try {
        const msg = JSON.parse(line);
        if (msg.error) p.reject(Error(msg.error));
        else p.resolve(msg.value);
      } catch {
        p.reject(Error("Respons tidak valid"));
      }
    });
    if (!smoke)
      recent = require("./recent.cjs").readRecent(
        app.getPath("userData"),
        app.getPath("appData"),
      );
    ipcMain.handle("studio", async (...args) => {
      try {
        return { data: await run(...args) };
      } catch (e) {
        return { error: e.message };
      }
    });
    win = new BrowserWindow({
      width: 1366,
      height: 768,
      backgroundColor: "#090909",
      minWidth: 874,
      minHeight: 500,
      icon: path.join(__dirname, "brand", "tejo.ico"),
      show: false,
      autoHideMenuBar: true,
      webPreferences: {
        sandbox: true,
        contextIsolation: true,
        nodeIntegration: false,
        preload: path.join(__dirname, "preload.cjs"),
      },
    });
    win.webContents.on("will-prevent-unload", () => {
      dialog.showMessageBoxSync(win, {
        message:
          "Selesaikan atau batalkan pekerjaan aktif sebelum menutup Tejo Card Studio.",
        buttons: ["Kembali"],
      });
    });
    win.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
    win.webContents.on("will-navigate", (e) => e.preventDefault());
    win.webContents.session.setPermissionRequestHandler((_, __, cb) =>
      cb(false),
    );
    win.webContents.on("console-message", (_, d) => {
      if (smoke) console.log(d.message);
    });
    if (!smoke) win.once("ready-to-show", () => win.show());
    await win.loadFile("index.html");
    if (smoke) {
      for (let i = 0; i < 100; i++) {
        if (
          await win.webContents.executeJavaScript(
            "document.querySelectorAll('.formats button').length===4",
          )
        )
          break;
        if (i === 99) throw Error("UI gagal");
        await new Promise((r) => setTimeout(r, 150));
      }
      const exposed = await win.webContents.executeJavaScript(
        "Object.keys(window.tj)",
      );
      if (Object.keys(require("./ops.json")).some((k) => !exposed.includes(k)))
        throw Error("Perintah desktop tidak lengkap");
      const ai = await rpc("aiSmoke");
      if (
        ai.faces !== 1 ||
        ai.score < 0.85 ||
        ai.opencv !== "4.14.0" ||
        ai.numpy !== "2.6.0" ||
        ai.model !==
          "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
      )
        throw Error("Smoke AI gagal");
      console.log("PASS YuNet CPU", JSON.stringify(ai));
      if (app.isPackaged && !(await rpc("info")).canon)
        throw Error("Bridge Canon hilang");
      if (
        !(await win.webContents.executeJavaScript(
          "document.title.includes('Tejo Card Studio') && document.querySelectorAll('nav .stop').length === 6 && document.querySelector('.brand img').naturalWidth > 0",
        ))
      )
        throw Error("Navigasi atau identitas tidak termuat");
      const scale = Number(
        app.commandLine.getSwitchValue("force-device-scale-factor") || "0",
      );
      const screen = await win.webContents.executeJavaScript(`(()=>{
        const root=document.documentElement;
        const bg=()=>getComputedStyle(document.body).backgroundColor;
        const dark=bg();
        document.querySelector(".themeButton").click();
        const light=bg();
        document.querySelector(".themeButton").click();
        return {dark,light,scale:devicePixelRatio,width:innerWidth,scroll:root.scrollWidth,
          api:["importSdk","detect","adjust"].every(op=>typeof window.tj[op]==="function")};
      })()`);
      if (
        !screen.api ||
        screen.dark !== "rgb(9, 9, 9)" ||
        screen.light !== "rgb(245, 246, 247)" ||
        screen.width !== screen.scroll ||
        (scale && Math.abs(screen.scale - scale) > 0.02)
      )
        throw Error("Tampilan paket " + JSON.stringify(screen));
      console.log("PASS tema dan skala", screen.scale);
      const temp = app.getPath("userData"),
        { root } = await rpc("create", {
          folder: temp,
          name: "Tes",
          sim: true,
        });
      const d = ["000001", "Demo", "Kru", "AMI", "", ""];
      await rpc("edit", { d });
      await rpc("select", { n: d[0], retake: false });
      await rpc("connect");
      let { result } = await rpc("capture");
      if (result.images.length !== 2) throw Error("Preview");
      await rpc("finish", { token: result.token });
      await rpc("tick");
      await rpc("create", { folder: temp, name: "Kontrol", sim: true });
      const { state } = await rpc("open", { folder: root });
      if (state.crew[0][1] !== "Simulasi") throw Error("Render gagal");
      const review = await rpc("select", {
        n: d[0],
        retake: true,
        review: true,
      });
      if (
        !review.result.photo ||
        review.result.thumbs.length !== 1 ||
        review.result.history.length !== 1
      )
        throw Error("Riwayat gagal");
      await rpc("revision", { id: review.result.history[0] });
      await rpc("finish");
      const sheet = path.join(temp, "Koreksi.xlsx");
      await rpc("sheet", { file: sheet });
      const checked = await rpc("reviewChanges", { file: sheet });
      if (checked.result.same !== 1 || checked.result.rows.length)
        throw Error("Snapshot Excel salah");
      const spec = (await rpc("library")).result.default;
      const uid = state.owners[d[0]];
      const view = await rpc("layoutPreview", { spec, uid, kind: "front" });
      if (!view.result.image || view.result.missing)
        throw Error("Preview UUID gagal");
      const version = (await rpc("saveLayout", { spec, draft: false })).result;
      if ((await rpc("readLayout", { id: version })).result.name !== spec.name)
        throw Error("Versi template gagal");
      console.log("PASS desktop");
      app.exit(0);
    }
  })
  .catch((e) => {
    console.error(e);
    app.exit(1);
  });
app.on("window-all-closed", () => app.quit());
app.on("will-quit", () => child?.stdin.end());
