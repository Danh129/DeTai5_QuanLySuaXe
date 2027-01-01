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

function layDanhSachLinhKienTheoHangMuc(hangMuc) {
  const key = String(hangMuc || "").trim().toLowerCase();
  if (!key) return PRODUCTS;

  const locTheoTen = PRODUCTS.filter(
    (item) => String(item.hang_muc || "").trim().toLowerCase() === key
  );
  if (locTheoTen.length) return locTheoTen;

  const mau = PRODUCTS.find(
    (item) => String(item.hang_muc || "").trim().toLowerCase() === key
  );
  const cateId =
    mau && mau.category_id !== undefined && mau.category_id !== null && mau.category_id !== ""
      ? String(mau.category_id)
      : "";

  if (cateId !== "") {
    const locTheoCate = PRODUCTS.filter((item) => String(item.category_id) === cateId);
    if (locTheoCate.length) return locTheoCate;
  }

  return [];
}


function taoOptionsHangMuc(selectedHangMuc = "") {
  const dsHangMuc = [...new Set(PRODUCTS.map((item) => item.hang_muc).filter(Boolean))];
  let html = `<option value="">-- Chọn hạng mục --</option>`;
  for (const hm of dsHangMuc) {
    const selected = String(hm) === String(selectedHangMuc) ? "selected" : "";
    html += `<option value="${hm}" ${selected}>${hm}</option>`;
  }
  return html;
}

function taoOptionsLinhKien(selectedId = "", hangMuc = "") {
  const ds = layDanhSachLinhKienTheoHangMuc(hangMuc);
  let html = `<option value="">-- Chọn linh kiện --</option>`;
  for (const item of ds) {
    const selected = String(item.id) === String(selectedId) ? "selected" : "";
    html += `<option value="${item.id}" ${selected}>${item.ten_linh_kien}</option>`;
  }
  return html;
}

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

  const item = selectLK && selectLK.value ? layItemTheoId(selectLK.value) : null;
  const tonGoc = item ? parseSo(item.so_luong_ton_kho) : 0;
  const donGia = item ? parseSo(item.don_gia) : parseSo(inpDonGia ? inpDonGia.value : 0);

  let soLuong = parseSo(inpSoLuong ? inpSoLuong.value : 0);
  if (soLuong < 0) {
    soLuong = 0;
    if (inpSoLuong) inpSoLuong.value = 0;
  }

  if (item && tonGoc <= 0) {
    if (thongBaoVuotTon) {
      alert(`"${item.ten_linh_kien}" đã hết tồn kho, vui lòng chọn linh kiện thay thế khác.`);
    }
    soLuong = 0;
    if (inpSoLuong) inpSoLuong.value = 0;
  }
  else if (item && soLuong > tonGoc) {
    if (thongBaoVuotTon) {
      alert(`"${item.ten_linh_kien}" chỉ còn tồn kho ${tonGoc}, vui lòng chọn số lượng phù hợp hoặc linh kiện thay thế.`);
    }
    soLuong = tonGoc;
    if (inpSoLuong) inpSoLuong.value = tonGoc;
  }

  const tonConLai = item ? Math.max(0, tonGoc - soLuong) : 0;
  const chiPhi = donGia * soLuong;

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
    const chiPhi = capNhatDong(tr, false);
    const tienCong = parseSo(tr.querySelector(".inp-tien-cong")?.value);
    tong += chiPhi + tienCong;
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
        ${taoOptionsLinhKien(data.linh_kien_id || "", data.hang_muc || "")}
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
    selectLK.innerHTML = taoOptionsLinhKien("", selectHM.value);
    selectLK.value = "";
    const inpDonGia = tr.querySelector(".inp-don-gia");
    const colTonKho = tr.querySelector(".col-ton-kho");
    if (inpDonGia) inpDonGia.value = 0;
    if (colTonKho) colTonKho.textContent = 0;
    capNhatDong(tr, false);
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

if (btnThemDong) {
  btnThemDong.addEventListener("click", () => themDong({ so_luong: 1 }));
}

function khoaBangChiTiet(locked) {
  if (!tbody) return;
  tbody.querySelectorAll("select, input").forEach((el) => {
    if (el.type === "hidden") return;
    if (el.tagName === "SELECT") {
      el.style.pointerEvents = locked ? "none" : "";
      el.style.backgroundColor = locked ? "#e2e8f0" : "";
    } else if (!el.classList.contains("inp-don-gia")) {
      el.readOnly = locked;
      el.style.backgroundColor = locked ? "#e2e8f0" : "";
    }
  });
}

if (btnTinhTien) {
  btnTinhTien.addEventListener("click", (e) => {
    e.preventDefault();

    const rows = tbody ? [...tbody.querySelectorAll("tr")] : [];
    const thieuTienCong = rows.some((tr) => {
      const lkVal = tr.querySelector(".inp-linh-kien")?.value;
      const soLuong = parseSo(tr.querySelector(".inp-so-luong")?.value);
      const tcRaw = tr.querySelector(".inp-tien-cong")?.value?.trim();
      const coDongHoatDong = Boolean(lkVal) && soLuong > 0;
      return coDongHoatDong && (tcRaw === "" || parseSo(tcRaw) <= 0);
    });

    if (thieuTienCong) {
      alert("Vui lòng nhập tiền công (> 0) cho các hạng mục sửa chữa trước khi tính tiền.");
      if (typeof window.setDaTinhTien === "function") {
        window.setDaTinhTien(false);
      }
      return;
    }

    const tong = tinhTongTien();
    const hopLe = tong > 0;
    if (typeof window.setDaTinhTien === "function") {
      window.setDaTinhTien(hopLe);
    }
    if (hopLe) {
      khoaBangChiTiet(true);
    } else {
      alert("Vui lòng chọn linh kiện hoặc nhập tiền công trước khi tính tiền.");
    }
  });
}

themDong({ so_luong: 1 });
if (lblTongCong) {
    lblTongCong.textContent = formatTien(0);
}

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
    khoaBangChiTiet(false)
    if (typeof tinhTongTien === "function") {
      tinhTongTien();
    } else if (lblTongCong) {
      lblTongCong.textContent = "0 Đ";
    }

    const txtGhiChu = document.getElementById("txtGhiChu");
    if (txtGhiChu) txtGhiChu.value = "";

    if (typeof window.setDaTinhTien === "function") {
      window.setDaTinhTien(false);
    }
    hienThiThongBaoHuyDon("Hủy lập phiếu sửa chữa thành công");
  });
}


function batCheDoDieuChinhGia() {
  if (!tbody) return;

  khoaBangChiTiet(false)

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
  if (typeof window.setDaTinhTien === "function") {
    window.setDaTinhTien(false);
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


(function () {
  const form = document.getElementById("formSuaChua");
  const tbody = document.getElementById("tbodyChiTiet");
  const btnLuu = document.getElementById("btnLuuPhieu");
  const hdnDaTinhTien = document.getElementById("hdnDaTinhTien");

  if (!form || !btnLuu) return;

  function setDaTinhTien(flag) {
    const val = flag ? "1" : "0";
    if (hdnDaTinhTien) hdnDaTinhTien.value = val;
    btnLuu.disabled = !flag;
    btnLuu.style.opacity = flag ? "1" : "0.55";
    btnLuu.style.cursor = flag ? "pointer" : "not-allowed";
    btnLuu.title = flag ? "" : "Vui lòng nhấn Tính tiền trước khi lưu phiếu";
  }

  setDaTinhTien(hdnDaTinhTien && hdnDaTinhTien.value === "1");
  window.setDaTinhTien = setDaTinhTien;

  tbody?.addEventListener("input", () => setDaTinhTien(false));
  tbody?.addEventListener("change", () => setDaTinhTien(false));
  document.getElementById("btnThemDong")?.addEventListener("click", () => {
    setDaTinhTien(false);
  });

  form.addEventListener("submit", (e) => {
    const submitter = e.submitter;
    const action = submitter ? submitter.value : "";

    if (action === "luu_phieu") {
      const daTinh = hdnDaTinhTien && hdnDaTinhTien.value === "1";
      if (!daTinh) {
        e.preventDefault();
        alert("Bạn phải nhấn 'Tính tiền' trước khi lưu phiếu sửa chữa.");
      }
    }
  });
})();

