// [UC5.2 & UC5.3] Quy định VAT và số xe tối đa
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".form-quy-dinh").forEach((form) => {
    const card = form.closest(".app-card");
    const btnThayDoi = card.querySelector(".btn-thay-doi");
    const btnLuu = form.querySelector('[type="submit"]');
    const btnHuy = form.querySelector(".btn-huy");
    const input = form.elements.giaTri;
    const laVat = form.dataset.loai === "vat";

    function dongMo(mo) {
      form.classList.toggle("d-none", !mo);
      btnThayDoi.classList.toggle("d-none", mo);
      QuanLy.hienLoi(form);
      input.value = mo ? card.querySelector(".gia-tri").textContent.trim() : "";
      if (mo) input.select();
    }

    function huy() {
      dongMo(false);
      QuanLy.thongBao(
        laVat ? "Đã hủy, giữ nguyên thuế VAT hiện tại." : "Đã hủy, giữ nguyên giới hạn hiện tại.", "info");
    }

    // Trả về thông báo lỗi, chuỗi rỗng nếu hợp lệ
    function kiemTra(v) {
      if (laVat) {
        return /^\d{1,3}(\.\d{1,2})?$/.test(v) && Number(v) <= 100
          ? "" : "Thuế VAT phải là số từ 0 đến 100, tối đa 2 chữ số thập phân.";
      }
      if (!/^\d{1,4}$/.test(v) || Number(v) <= 0) return "Số xe tối đa phải là số nguyên từ 1 đến 9999.";
      const daNhan = Number(document.getElementById("so-xe-hom-nay").textContent);
      return Number(v) < daNhan
        ? `Hôm nay đã tiếp nhận ${daNhan} xe. Vui lòng nhập giới hạn từ ${daNhan} trở lên.` : "";
    }

    btnThayDoi.addEventListener("click", () => dongMo(true));
    btnHuy.addEventListener("click", huy);
    form.addEventListener("keydown", (e) => { if (e.key === "Escape" && !btnLuu.disabled) huy(); });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (btnLuu.disabled) return;
      const v = input.value.trim().replace(",", ".");
      const loi = kiemTra(v);
      if (loi) return QuanLy.hienLoi(form, { giaTri: loi }, loi);

      btnLuu.disabled = btnHuy.disabled = true;
      const kq = await QuanLy.api(form.dataset.api, "PUT", { giaTri: v });
      btnLuu.disabled = btnHuy.disabled = false;
      if (!kq.success) return QuanLy.hienLoi(form, kq.errors, kq.message);

      card.querySelector(".gia-tri").textContent = kq.data.giaTri;
      card.querySelector(".ngay-ap-dung").textContent = kq.data.ngayApDung;
      card.querySelector(".nguoi-cap-nhat").textContent = kq.data.nguoiCapNhat || "-";
      document.getElementById("so-xe-hom-nay").textContent = kq.soXeHomNay;
      dongMo(false);
      QuanLy.thongBao(kq.message);
    });
  });
});
