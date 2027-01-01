// [UC5.1] Danh mục linh kiện
document.addEventListener("DOMContentLoaded", () => {
  const bang = document.getElementById("bang-linh-kien");
  const soDong = document.getElementById("so-luong-dong");
  const oTuKhoa = document.getElementById("tu-khoa");
  const oTrangThai = document.getElementById("loc-trang-thai");
  const form = document.getElementById("form-linh-kien");
  const elModal = document.getElementById("modal-linh-kien");
  const modal = new bootstrap.Modal(elModal);
  const elNgung = document.getElementById("modal-ngung");
  const modalNgung = new bootstrap.Modal(elNgung);
  const btnLuu = form.querySelector('[type="submit"]');
  const btnNgung = document.getElementById("btn-xac-nhan-ngung");

  let dangSua = null;   // null = thêm mới
  let dangNgung = null;
  let daXong = false;   // phân biệt đóng do Lưu hay do Hủy
  let lanTai = 0;

  const tienVnd = (n) => Math.round(n).toLocaleString("vi-VN") + " Đ";

  function o(noiDung, lop = "") {
    const td = document.createElement("td");
    td.className = lop;
    td.append(noiDung);
    return td;
  }

  function nut(chu, lop, hanhDong, ma) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = `btn btn-sm ${lop} me-1`;
    b.textContent = chu;
    b.dataset.hanhDong = hanhDong;
    b.dataset.ma = ma;
    return b;
  }

  function veBang(ds) {
    soDong.textContent = `${ds.length} linh kiện`;
    if (!ds.length) {
      const tr = document.createElement("tr");
      const td = o("Không tìm thấy linh kiện phù hợp.", "text-center text-muted py-3");
      td.colSpan = 7;
      tr.append(td);
      bang.replaceChildren(tr);
      return;
    }
    bang.replaceChildren(...ds.map((lk) => {
      const dangDung = lk.trangThai === "Đang sử dụng";
      const badge = document.createElement("span");
      badge.className = `badge ${dangDung ? "bg-success" : "bg-secondary"}`;
      badge.textContent = lk.trangThai;

      const thaoTac = o("", "text-center");
      thaoTac.append(nut("Sửa", "btn-outline-primary", "sua", lk.maLK));
      if (dangDung) thaoTac.append(nut("Ngừng sử dụng", "btn-outline-danger", "ngung", lk.maLK));

      const tr = document.createElement("tr");
      tr.append(
        o(lk.maLK, "fw-semibold"), o(lk.tenLK), o(lk.donViTinh),
        o(tienVnd(lk.donGia), "text-end"), o(String(lk.soLuongTon), "text-end"),
        o(badge, "text-center"), thaoTac,
      );
      return tr;
    }));
  }

  async function taiDanhSach() {
    const lan = ++lanTai;
    const tham = new URLSearchParams({ q: oTuKhoa.value, trang_thai: oTrangThai.value });
    const kq = await QuanLy.api(`/api/linh-kien?${tham}`);
    if (lan !== lanTai) return; // bỏ kết quả của lần gõ cũ
    if (kq.success) veBang(kq.data);
    else QuanLy.thongBao(kq.message, "danger");
  }

  let henGio;
  oTuKhoa.addEventListener("input", () => {
    clearTimeout(henGio);
    henGio = setTimeout(taiDanhSach, 250);
  });
  oTrangThai.addEventListener("change", taiDanhSach);

  function moForm(lk) {
    dangSua = lk;
    daXong = false;
    form.reset();
    QuanLy.hienLoi(form);
    document.getElementById("tieu-de-modal").textContent =
      lk ? `Sửa linh kiện ${lk.maLK}` : "Thêm linh kiện";
    document.getElementById("o-nhom").classList.toggle("d-none", Boolean(lk));
    if (lk) {
      ["tenLK", "donViTinh", "donGia", "soLuongTon"].forEach((f) => { form.elements[f].value = lk[f]; });
    }
    modal.show();
  }

  document.getElementById("btn-them").addEventListener("click", () => moForm(null));

  bang.addEventListener("click", async (e) => {
    const b = e.target.closest("button[data-hanh-dong]");
    if (!b) return;
    const kq = await QuanLy.api(`/api/linh-kien/${encodeURIComponent(b.dataset.ma)}`);
    if (!kq.success) return QuanLy.thongBao(kq.message, "danger");
    if (b.dataset.hanhDong === "sua") {
      moForm(kq.data);
    } else {
      dangNgung = kq.data;
      daXong = false;
      document.getElementById("ten-ngung").textContent = `${kq.data.maLK} - ${kq.data.tenLK}`;
      modalNgung.show();
    }
  });

  function kiemTra(d) {
    const loi = {};
    if (!d.tenLK.trim()) loi.tenLK = "Tên linh kiện không được để trống.";
    if (!d.donViTinh.trim()) loi.donViTinh = "Đơn vị tính không được để trống.";
    if (!(Number(d.donGia) > 0)) loi.donGia = "Đơn giá phải lớn hơn 0.";
    if (!/^\d+$/.test(d.soLuongTon)) loi.soLuongTon = "Số lượng tồn phải là số nguyên từ 0 trở lên.";
    return loi;
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(form));
    const loi = kiemTra(d);
    if (Object.keys(loi).length) {
      return QuanLy.hienLoi(form, loi, "Dữ liệu không hợp lệ, vui lòng nhập lại.");
    }
    QuanLy.hienLoi(form);
    if (dangSua) d.soLuongTonCu = dangSua.soLuongTon;

    btnLuu.disabled = true; // chống bấm Lưu 2 lần
    const kq = dangSua
      ? await QuanLy.api(`/api/linh-kien/${encodeURIComponent(dangSua.maLK)}`, "PUT", d)
      : await QuanLy.api("/api/linh-kien", "POST", d);
    btnLuu.disabled = false;

    if (!kq.success) return QuanLy.hienLoi(form, kq.errors, kq.message);
    daXong = true;
    modal.hide();
    QuanLy.thongBao(kq.message);
    taiDanhSach();
  });

  btnNgung.addEventListener("click", async () => {
    btnNgung.disabled = true;
    const kq = await QuanLy.api(
      `/api/linh-kien/${encodeURIComponent(dangNgung.maLK)}/ngung-su-dung`, "PATCH", {});
    btnNgung.disabled = false;
    daXong = true;
    modalNgung.hide();
    QuanLy.thongBao(kq.message, kq.success ? "success" : "danger");
    taiDanhSach();
  });

  // Hủy, nút X, phím Esc, bấm ra ngoài: đều reset và báo đã hủy
  elModal.addEventListener("hidden.bs.modal", () => {
    form.reset();
    QuanLy.hienLoi(form);
    if (!daXong) QuanLy.thongBao(dangSua ? "Đã hủy cập nhật linh kiện." : "Đã hủy thêm linh kiện.", "info");
  });
  elNgung.addEventListener("hidden.bs.modal", () => {
    if (!daXong) QuanLy.thongBao("Đã hủy thao tác ngừng sử dụng.", "info");
  });
  elModal.addEventListener("shown.bs.modal", () => form.elements.tenLK.focus());

  veBang(window.DS_LINH_KIEN);
});
