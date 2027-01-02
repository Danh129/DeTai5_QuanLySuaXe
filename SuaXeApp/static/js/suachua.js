
document.addEventListener("DOMContentLoaded", () => {
    const cfg = window.SUA_CHUA_CONFIG;
    const tbody = document.getElementById("tbody-chi-tiet");
    if (!cfg || !tbody) return;

    const DS_LINH_KIEN = cfg.dsLinhKien || [];
    const DS_DANH_MUC_LOI = cfg.dsDanhMucLoi || [];
    const CO_XE_INFO = Boolean(cfg.coXeInfo);

    const TIEN_CONG_BY_HM = Object.fromEntries(
        DS_DANH_MUC_LOI.map((x) => [x.ten_loi, x.tien_cong_mac_dinh])
    );
    const DS_HANG_MUC = DS_DANH_MUC_LOI.length
        ? DS_DANH_MUC_LOI.map((x) => x.ten_loi)
        : [...new Set(DS_LINH_KIEN.map((x) => x.hang_muc).filter(Boolean))];

    const form = document.getElementById("form-sua-chua");
    const tongEl = document.getElementById("tong-tien-hien-thi");
    const inpDaTinh = document.getElementById("inp-da-tinh-tien");
    const btnLuu = document.getElementById("btn-luu-phieu");
    const btnThemDong = document.getElementById("btn-them-dong");
    const btnTinhTien = document.getElementById("btn-tinh-tien");
    const btnDieuChinh = document.getElementById("btn-dieu-chinh");
    const btnHuyDon = document.getElementById("btn-huy-don");

    let choSuaTienCong = false;

    const baoThongBao = (noiDung, tieuDe = "Thông báo") => {
        if (typeof hienThongBao === "function") hienThongBao(noiDung, tieuDe);
        else alert(noiDung);
    };

    const formatVnd = (n) => Number(n || 0).toLocaleString("vi-VN") + " Đ";

    function danhDauChuaTinh() {
        if (inpDaTinh) inpDaTinh.value = "0";
        if (btnLuu) btnLuu.disabled = true;
    }

    function capNhatStt() {
        tbody.querySelectorAll("tr").forEach((tr, i) => {
            tr.querySelector(".cell-stt").textContent = i + 1;
        });
    }

    function taoOptionsLinhKien() {
        return `<option value="">-- Chọn linh kiện --</option>` +
            DS_LINH_KIEN.map((lk) => `<option value="${lk.id}">${lk.ten_linh_kien}</option>`).join("");
    }

    function capNhatDong(tr) {
        const selLk = tr.querySelector(".sel-lk");
        const item = DS_LINH_KIEN.find((x) => x.id === selLk.value);
        const giaInput = tr.querySelector(".inp-gia");
        const tonCell = tr.querySelector(".cell-ton");
        const slInput = tr.querySelector(".inp-sl");
        const chiPhiCell = tr.querySelector(".cell-chiphi");
        const tienCong = Math.max(0, parseFloat(tr.querySelector(".inp-tien-cong").value || "0"));

        if (item) {
            giaInput.value = item.don_gia;
            tonCell.textContent = item.so_luong_ton_kho;

            if (item.so_luong_ton_kho <= 0) {
                baoThongBao(`Linh kiện "${item.ten_linh_kien}" đã hết tồn kho.`, "Cảnh báo tồn kho");
                selLk.value = "";
                giaInput.value = 0;
                tonCell.textContent = 0;
                chiPhiCell.textContent = formatVnd(tienCong);
                return tienCong;
            }

            let sl = Math.max(0, parseInt(slInput.value || "0", 10));
            if (sl > item.so_luong_ton_kho) {
                baoThongBao(
                    `Linh kiện "${item.ten_linh_kien}" chỉ còn tồn kho ${item.so_luong_ton_kho}.`,
                    "Vượt tồn kho"
                );
                sl = item.so_luong_ton_kho;
                slInput.value = sl;
            }

            const chiPhi = item.don_gia * sl + tienCong;
            chiPhiCell.textContent = formatVnd(chiPhi);
            return chiPhi;
        }

        giaInput.value = 0;
        tonCell.textContent = 0;
        chiPhiCell.textContent = formatVnd(tienCong);
        return tienCong;
    }

    function themDong() {
        const tr = document.createElement("tr");
        const hmOptions = `<option value="">-- Chọn hạng mục --</option>` +
            DS_HANG_MUC.map((hm) => `<option value="${hm}">${hm}</option>`).join("");
        const khoaAttr = choSuaTienCong ? "" : "readonly";
        const khoaClass = choSuaTienCong ? "" : "bg-light";

        tr.innerHTML = `
            <td class="text-center cell-stt">1</td>
            <td>
                <select name="hang_muc[]" class="form-select form-select-sm sel-hm">
                    ${hmOptions}
                </select>
            </td>
            <td>
                <input type="number" class="form-control form-control-sm text-end inp-gia bg-light" value="0" readonly>
            </td>
            <td>
                <select name="linh_kien_id[]" class="form-select form-select-sm sel-lk">
                    ${taoOptionsLinhKien()}
                </select>
            </td>
            <td class="text-center cell-ton">0</td>
            <td>
                <input type="number" name="so_luong[]" class="form-control form-control-sm inp-sl" min="0" value="1">
            </td>
            <td>
                <input type="number" name="tien_cong[]" class="form-control form-control-sm inp-tien-cong ${khoaClass}"
                       min="0" step="10000" placeholder="VNĐ" ${khoaAttr}>
            </td>
            <td class="text-end fw-semibold cell-chiphi">0 Đ</td>
        `;

        const selHm = tr.querySelector(".sel-hm");
        const selLk = tr.querySelector(".sel-lk");
        const inpTienCong = tr.querySelector(".inp-tien-cong");

        selHm.addEventListener("change", () => {
            inpTienCong.value = selHm.value ? (TIEN_CONG_BY_HM[selHm.value] ?? 0) : "";
            capNhatDong(tr);
            danhDauChuaTinh();
        });
        selLk.addEventListener("change", () => { capNhatDong(tr); danhDauChuaTinh(); });
        tr.querySelector(".inp-sl").addEventListener("input", () => { capNhatDong(tr); danhDauChuaTinh(); });
        inpTienCong.addEventListener("input", () => { capNhatDong(tr); danhDauChuaTinh(); });

        tbody.appendChild(tr);
        capNhatStt();
    }

    function resetBang() {
        choSuaTienCong = false;
        form?.reset();
        tbody.innerHTML = "";
        if (tongEl) tongEl.textContent = "0 Đ";
        danhDauChuaTinh();
        themDong();
    }

    btnThemDong?.addEventListener("click", themDong);

    btnDieuChinh?.addEventListener("click", () => {
        choSuaTienCong = true;
        document.querySelectorAll(".inp-tien-cong").forEach((el) => {
            el.readOnly = false;
            el.classList.remove("bg-light");
        });
        document.querySelector(".inp-tien-cong")?.focus();
    });

    btnHuyDon?.addEventListener("click", resetBang);

    btnTinhTien?.addEventListener("click", () => {
        let tong = 0;
        tbody.querySelectorAll("tr").forEach((tr) => { tong += capNhatDong(tr); });
        if (tongEl) tongEl.textContent = formatVnd(tong);

        if (tong <= 0) {
            baoThongBao("Vui lòng chọn ít nhất 1 hạng mục hoặc linh kiện trước khi tính tiền.");
            danhDauChuaTinh();
            return;
        }
        if (CO_XE_INFO) {
            if (inpDaTinh) inpDaTinh.value = "1";
            if (btnLuu) btnLuu.disabled = false;
        } else {
            baoThongBao("Vui lòng tra cứu mã phiếu tiếp nhận hoặc biển số xe trước khi lưu phiếu.", "Chưa chọn xe");
        }
    });

    themDong();
});