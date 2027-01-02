
document.addEventListener("DOMContentLoaded", () => {
    const cfg = window.THANH_TOAN_CONFIG;
    const inpVat = document.getElementById("inp-vat");
    if (!cfg || !inpVat) return;

    const MA_PSC = cfg.maPsc || "";
    const TONG_TRUOC_THUE = Number(cfg.tongTruocThue || 0);
    const VIETQR_CFG = cfg.vietqrCfg || {};

    const txtVat = document.getElementById("txt-vat");
    const txtTongTt = document.getElementById("txt-tong-tt");
    const selPt = document.getElementById("sel-phuong-thuc");
    const boxTienMat = document.getElementById("box-tien-mat");
    const boxVietQr = document.getElementById("box-vietqr");
    const imgVietQr = document.getElementById("img-vietqr");
    const qrSoTien = document.getElementById("qr-so-tien");
    const inpKhachDua = document.getElementById("inp-khach-dua");
    const txtTienThua = document.getElementById("txt-tien-thua");
    const btnDuTien = document.getElementById("btn-du-tien");
    const btnXacNhan = document.getElementById("btn-xac-nhan-tt");

    const formatVnd = (n) => Number(n || 0).toLocaleString("vi-VN") + " Đ";

    function getTongThanhToan() {
        const vatRate = Math.min(100, Math.max(0, parseFloat(inpVat.value || "0")));
        const tienVat = Math.round((TONG_TRUOC_THUE * vatRate) / 100);
        return { tienVat, tong: Math.round(TONG_TRUOC_THUE + tienVat) };
    }

    function capNhatAnhVietQr(tong) {
        const noiDung = `SUAXE ${MA_PSC}`;
        imgVietQr.src =
            `https://img.vietqr.io/image/${encodeURIComponent(VIETQR_CFG.BANK_ID)}-${encodeURIComponent(VIETQR_CFG.ACCOUNT_NO)}-${encodeURIComponent(VIETQR_CFG.TEMPLATE)}.png` +
            `?amount=${tong}&addInfo=${encodeURIComponent(noiDung)}&accountName=${encodeURIComponent(VIETQR_CFG.ACCOUNT_NAME)}`;
        qrSoTien.textContent = formatVnd(tong);
    }

    function capNhatTinhToan() {
        const { tienVat, tong } = getTongThanhToan();
        txtVat.textContent = formatVnd(tienVat);
        txtTongTt.textContent = formatVnd(tong);

        if (selPt.value === "Chuyển khoản") {
            boxTienMat.classList.add("d-none");
            boxVietQr.classList.remove("d-none");
            inpKhachDua.value = tong;
            capNhatAnhVietQr(tong);
            btnXacNhan.disabled = tong <= 0;
            return;
        }

        boxVietQr.classList.add("d-none");
        boxTienMat.classList.remove("d-none");

        if (selPt.value !== "Tiền mặt") {
            inpKhachDua.value = tong;
            inpKhachDua.readOnly = true;
            btnDuTien.classList.add("d-none");
            txtTienThua.textContent = formatVnd(0);
            txtTienThua.classList.remove("text-danger");
            txtTienThua.classList.add("text-success");
            btnXacNhan.disabled = tong <= 0;
            return;
        }

        inpKhachDua.readOnly = false;
        btnDuTien.classList.remove("d-none");
        const khachDua = parseFloat(inpKhachDua.value || "0");
        const thua = khachDua - tong;

        if (thua < 0) {
            txtTienThua.textContent = "Thiếu " + formatVnd(Math.abs(thua));
            txtTienThua.classList.remove("text-success");
            txtTienThua.classList.add("text-danger");
            btnXacNhan.disabled = true;
        } else {
            txtTienThua.textContent = formatVnd(thua);
            txtTienThua.classList.remove("text-danger");
            txtTienThua.classList.add("text-success");
            btnXacNhan.disabled = tong <= 0;
        }
    }

    btnDuTien?.addEventListener("click", () => {
        inpKhachDua.value = getTongThanhToan().tong;
        capNhatTinhToan();
    });
    inpVat.addEventListener("input", capNhatTinhToan);
    selPt.addEventListener("change", capNhatTinhToan);
    inpKhachDua.addEventListener("input", capNhatTinhToan);

    inpKhachDua.value = getTongThanhToan().tong;
    capNhatTinhToan();
});