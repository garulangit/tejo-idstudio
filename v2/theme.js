// Sebelum CSS dan bootstrap Angular, tanpa skrip inline.
try {
  if (localStorage.getItem("tejo-theme") === "light")
    document.documentElement.dataset.theme = "light";
} catch {
  // Tema bawaan tetap gelap jika penyimpanan lokal tidak tersedia.
}
