document.addEventListener("DOMContentLoaded", () => {
  const inputBienSo = document.getElementById("bien_so");
  const inputTenKhach = document.getElementById("ten_khach");
  const inputNgayNhan = document.getElementById("ngay_nhan");
  const inputMaPtn = document.getElementById("ma_ptn");

  const previewBienSo = document.getElementById("preview_bien_so");
  const previewTenKhach = document.getElementById("preview_ten_khach");
  const previewMaPtn = document.getElementById("preview_ma_ptn");

  inputBienSo?.addEventListener("input", () => {
    const val = inputBienSo.value.trim().toUpperCase();
    if (previewBienSo) previewBienSo.textContent = val || "-";
  });

  inputTenKhach?.addEventListener("input", () => {
    const val = inputTenKhach.value.trim();
    if (previewTenKhach) previewTenKhach.textContent = val || "-";
  });

  let maTimer = null;
  async function capNhatMaPtnGoiY() {
    const ngay = (inputNgayNhan?.value || "").trim();
    if (!ngay) return;
    try {
      const res = await fetch(`/api/ma-ptn-moi?ngay=${encodeURIComponent(ngay)}`);
      if (!res.ok) return;
      const data = await res.json();
      if (data.ma_ptn) {
        if (inputMaPtn) inputMaPtn.value = data.ma_ptn;
        if (previewMaPtn) previewMaPtn.textContent = data.ma_ptn;
      }
    } catch (e) {
      // Bỏ qua lỗi mạng tạm thời khi đang gõ ngày
    }
  }

  inputNgayNhan?.addEventListener("input", () => {
    clearTimeout(maTimer);
    maTimer = setTimeout(capNhatMaPtnGoiY, 250);
  });
  inputNgayNhan?.addEventListener("change", capNhatMaPtnGoiY);
});