const PRODUCTS = Array.isArray(window.PRODUCTS) ? window.PRODUCTS
    : (Array.isArray(window.LINH_KIEN_LIST) ? window.LINH_KIEN_LIST : []);

const tbody = document.getElementById("tbodyChiTiet");
const btnThemDong = document.getElementById("btnThemDong");
const lblTongCong = document.getElementById("lblTongCong");
const btnTinhTien = document.getElementById("btnTinhTien");
const btnHuyDon = document.getElementById("btnHuyDon");
const btnDieuChinhGia = document.getElementById("btnDieuChinhGia");


function formatTien(so) {
  const num = Math.round(Number(so || 0));
  return `${num.toLocaleString("vi-VN")} Đ`;
}

function parseSo(val) {
  const num = Number(String(val ?? "0").replace(/[^\d.-]/g, ""));
  return Number.isNaN(num) ? 0 : num;
}

function layItemTheoId(id) {
  return PRODUCTS.find((item) => String(item.id) === String(id)) || null;
}

function layItemTheoHangMuc(hangMuc) {
  const key = String(hangMuc || "").trim().toLowerCase();
  if (!key) return null;
  return PRODUCTS.find((item) => String(item.hang_muc || "").trim().toLowerCase() === key) || null;
}

//Tạo thẻ options cho ô hạng mục
function taoOptionsHangMuc(selectedHangMuc = "") {
  const dsHangMuc = [...new Set(PRODUCTS.map((item) => item.hang_muc).filter(Boolean))];
  let html = `<option value="">-- Chọn hạng mục --</option>`;
  for (const hm of dsHangMuc) {
    const selected = String(hm) === String(selectedHangMuc) ? "selected" : "";
    html += `<option value="${hm}" ${selected}>${hm}</option>`;
  }
  return html;
}

//Tạo thẻ options cho ô linh kiện
function taoOptionsLinhKien(selectedId = "") {
  let html = `<option value="">-- Chọn linh kiện --</option>`;
  for (const item of PRODUCTS) {
    const selected = String(item.id) === String(selectedId) ? "selected" : "";
    html += `<option value="${item.id}" ${selected}>${item.ten_linh_kien}</option>`;
  }
  return html;
}

//Cho số thứ tự tăng dần tự động
function capNhatSTT() {
  if (!tbody) return;
  tbody.querySelectorAll("tr").forEach((tr, index) => {
    const colStt = tr.querySelector(".col-stt");
    if (colStt) colStt.textContent = index + 1;
  });
}

function capNhatDong(tr, thongBaoVuotTon = false) {
  const selectLK = tr.querySelector(".inp-linh-kien");
  const inpDonGia = tr.querySelector(".inp-don-gia");
  const colTonKho = tr.querySelector(".col-ton-kho");
  const inpSoLuong = tr.querySelector(".inp-so-luong");
  const colChiPhi = tr.querySelector(".col-chi-phi");
  const inpChiPhi = tr.querySelector(".inp-chi-phi");

  //Lấy thông tin linh kiện đang chọn
  const item = selectLK && selectLK.value ? layItemTheoId(selectLK.value) : null;
  const tonGoc = item ? parseSo(item.so_luong_ton_kho) : 0;
  const donGia = item ? parseSo(item.don_gia) : parseSo(inpDonGia ? inpDonGia.value : 0);

  let soLuong = parseSo(inpSoLuong ? inpSoLuong.value : 0);
  if (soLuong < 0) {
    soLuong = 0;
    if (inpSoLuong) inpSoLuong.value = 0;
  }

  //Chặn kh cho nhập số lượng khi nhập quá số lượng tồn kho gốc
  if (item && soLuong > tonGoc) {
    if (thongBaoVuotTon) {
      alert(`"${item.ten_linh_kien}" chỉ còn tồn kho ${tonGoc}!`);
    }
    soLuong = tonGoc;
    if (inpSoLuong) inpSoLuong.value = tonGoc;
  }

  //Tính lại tồn kho và chi phí
  const tonConLai = item ? Math.max(0, tonGoc - soLuong) : 0;
  const chiPhi = donGia * soLuong;

  //Hiển thị kết quả ra giao diện
  if (inpDonGia) inpDonGia.value = donGia;
  if (colTonKho) colTonKho.textContent = tonConLai;
  if (colChiPhi) colChiPhi.textContent = formatTien(chiPhi);
  if (inpChiPhi) inpChiPhi.value = chiPhi;

  return chiPhi;
}

function tinhTongTien() {
  if (!tbody || !lblTongCong) return 0;
  let tong = 0;
  tbody.querySelectorAll("tr").forEach((tr) => {
    tong += capNhatDong(tr, false);
  });
  lblTongCong.textContent = formatTien(tong);
  return tong;
}


function themDong(data = {}) {
  if (!tbody) return;

  const sttMoi = tbody.querySelectorAll("tr").length + 1;
  const soLuongInit = data.so_luong ?? 1;
  const tienCongInit = data.tien_cong ?? "";

  const tr = document.createElement("tr");
  tr.innerHTML = `
    <td class="col-stt">${sttMoi}</td>
    <td>
      <select name="hang_muc[]" class="inp-hang-muc" style="width: 100%;">
        ${taoOptionsHangMuc(data.hang_muc || "")}
      </select>
    </td>
    <td>
      <input
        type="number"
        name="don_gia[]"
        class="inp-don-gia"
        value="0"
        readonly
        style="width: 100%; text-align: right; background-color: #f1f5f9;"
      />
    </td>
    <td>
      <select name="linh_kien_id[]" class="inp-linh-kien" style="width: 100%;">
        ${taoOptionsLinhKien(data.linh_kien_id || "")}
      </select>
    </td>
    <td class="col-ton-kho">0</td>
    <td>
      <input
        type="number"
        name="so_luong[]"
        class="inp-so-luong"
        value="${soLuongInit}"
        min="0"
        style="width: 100%; text-align: center;"
      />
    </td>
    

    <td>
      <input
        type="number"
        name="tien_cong[]"
        class="inp-tien-cong"
        value="${tienCongInit}"
        min="0"
        step="1000"
        placeholder="VNĐ"
        style="width: 100%; min-width: 110px; text-align: right;"
      />
    </td>
    

    <td>
      <span class="col-chi-phi">0 Đ</span>
      <input type="hidden" name="chi_phi[]" class="inp-chi-phi" value="0" />
    </td>
  `;

  const selectHM = tr.querySelector(".inp-hang-muc");
  const selectLK = tr.querySelector(".inp-linh-kien");
  const inpSoLuong = tr.querySelector(".inp-so-luong");

  selectHM.addEventListener("change", () => {
    const item = layItemTheoHangMuc(selectHM.value);
    if (item) {
      selectLK.value = item.id;
    }
    capNhatDong(tr, true);
  });

  selectLK.addEventListener("change", () => {
    const item = layItemTheoId(selectLK.value);
    if (item && item.hang_muc) {
      selectHM.value = item.hang_muc;
    }
    capNhatDong(tr, true);
  });

  inpSoLuong.addEventListener("input", () => {
    capNhatDong(tr, true);
  });

  tbody.appendChild(tr);
  capNhatSTT();
  capNhatDong(tr, false);


  const inpTienCong = tr.querySelector(".inp-tien-cong");
  if (inpTienCong) {
    inpTienCong.disabled = false;
    inpTienCong.readOnly = false;
    inpTienCong.addEventListener("input", () => {
    if (inpTienCong.value !== "" && Number(inpTienCong.value) < 0) {
      inpTienCong.value = 0;
    }
  });
}
}

//Bắt sự kiện thêm dòng
if (btnThemDong) {
  btnThemDong.addEventListener("click", () => themDong({ so_luong: 1 }));
}

//Bắt sự kiện tính tiền
if (btnTinhTien) {
  btnTinhTien.addEventListener("click", (e) => {
    e.preventDefault();
    tinhTongTien();
  });
}

// Tạo sẵn 1 dòng khi mở trang
themDong({ so_luong: 1 });
if (lblTongCong) {
    lblTongCong.textContent = formatTien(0);
}


//Hủy Đơn
function hienThiThongBaoHuyDon(nd){
  const boxThongBao = document.getElementById("thongBaoHuy") || document.querySelector(".alert-info");
  if (boxThongBao) {
    boxThongBao.textContent = nd;
    boxThongBao.style.display = "block";
  } else {
    alert(nd);
  }
}
if (btnHuyDon && tbody) {
  btnHuyDon.addEventListener("click", () => {
    tbody.innerHTML = "";
    if (typeof themDong === "function") {
      themDong({ so_luong: 1, tien_cong: "" });
    }
    if (typeof tinhTongTien === "function") {
      tinhTongTien();
    } else if (lblTongCong) {
      lblTongCong.textContent = "0 Đ";
    }

    const txtGhiChu = document.getElementById("txtGhiChu");
    if (txtGhiChu) txtGhiChu.value = "";

    hienThiThongBaoHuyDon("Hủy lập phiếu sửa chữa thành công");
  });
}

// Điều chỉnh giá
function batCheDoDieuChinhGia() {
  if (!tbody) return;

  const rows = tbody.querySelectorAll("tr");
  rows.forEach((row) => {
    row.querySelectorAll("select, input").forEach((el) => {
      el.disabled = false;
      if (!el.classList.contains("inp-don-gia")) {
        el.readOnly = false;
      }
    });
  });

  if (typeof capNhatSTT === "function") {
    capNhatSTT();
  }
  if (typeof tinhTongTien === "function") {
    tinhTongTien();
  }

  const firstControl = tbody.querySelector("tr select, tr input[type='number']");
  if (firstControl) {
    firstControl.focus();
  }

  const boxThongBao = document.getElementById("thongBaoHuy") || document.querySelector(".alert-info");
  if (boxThongBao) {
    boxThongBao.textContent = "Đang điều chỉnh hạng mục/linh kiện — hệ thống sẽ tự tính lại tiền để báo giá lại.";
    boxThongBao.style.display = "block";
  }
}

if (btnDieuChinhGia) {
  btnDieuChinhGia.addEventListener("click", (e) => {
    e.preventDefault();
    batCheDoDieuChinhGia();
  });
}

