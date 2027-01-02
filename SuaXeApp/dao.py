import hashlib
import json
import re  # [UC5 - THÊM MỚI]
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask_login import current_user
from sqlalchemy import desc, func
from sqlalchemy.exc import IntegrityError

from SuaXeApp import db
from SuaXeApp.models import (
    BaoCaoThongKe,
    ChiTietLinhKien,
    ChiTietSuaChua,
    DanhMucLoi,
    HoaDon,
    KhachHang,
    LinhKien,
    LoaiXe,
    NhanVien,
    PhieuSuaChua,
    PhieuTiepNhan,
    QuyDinh,
    RoleEnum,
    Xe,
)


PREFIX_TO_MA_LOI = {
    "LK_BD_": "LOI_BD",
    "LK_PL_": "LOI_PL",
    "LK_DC_": "LOI_DC",
    "LK_LG_": "LOI_LG",
}

# ==============================================================================
# HẰNG SỐ TRẠNG THÁI & KIỂM SOÁT LUỒNG PTN -> PSC -> HÓA ĐƠN
# ==============================================================================
TT_CHO_SUA = "Chờ sửa chữa"
TT_DANG_SUA = "Đang sửa chữa"
TT_CHO_THANH_TOAN = "Đã sửa xong - Chờ thanh toán"
TT_HOAN_TAT = "Đã hoàn tất"

TRANG_THAI_SUA_CHUA_HOP_LE = (TT_CHO_SUA, TT_DANG_SUA, TT_CHO_THANH_TOAN)
TRANG_THAI_PTN_DA_DONG = (TT_HOAN_TAT, "Đã thanh toán")


def auth_user(username: str, password: str):
    if not username or not password:
        return None
    pw_hash = hashlib.md5(password.strip().encode("utf-8")).hexdigest()
    return NhanVien.query.filter(
        NhanVien.tenDangNhap == username.strip(),
        NhanVien.matKhau == pw_hash,
        NhanVien.trangThai == "Đang làm việc",
    ).first()


def get_user_by_id(user_id: str):
    return db.session.get(NhanVien, user_id)


def get_ma_nv_mac_dinh(vai_tro) -> str:
    role = RoleEnum[vai_tro] if isinstance(vai_tro, str) else vai_tro

    if current_user and current_user.is_authenticated and current_user.vaiTro == role:
        return current_user.maNV

    nv = (
        NhanVien.query.filter(
            NhanVien.vaiTro == role,
            NhanVien.trangThai == "Đang làm việc",
        )
        .order_by(NhanVien.maNV.asc())
        .first()
    )
    if not nv:
        raise RuntimeError(
            f"Chưa có nhân viên vai trò '{role.value}' trong bảng NhanVien."
        )
    return nv.maNV


def parse_ngay(ngay_str: str | None) -> datetime:
    if ngay_str:
        for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(ngay_str.strip(), fmt)
            except ValueError:
                continue
    return datetime.now()


def to_decimal(val, default="0") -> Decimal:
    try:
        text = str(val).strip()
        if not text:
            return Decimal(default)
        d = Decimal(text)
        return d if d >= 0 else Decimal("0")
    except (InvalidOperation, TypeError, ValueError):
        return Decimal(default)


def _generate_seq_code(col, prefix: str, digits: int = 3) -> str:
    last = (
        db.session.query(col)
        .filter(col.like(f"{prefix}%"))
        .order_by(desc(col))
        .first()
    )
    next_seq = 1
    if last and last[0]:
        tail = last[0][len(prefix):]
        if tail.isdigit():
            next_seq = int(tail) + 1
    return f"{prefix}{next_seq:0{digits}d}"


def generate_ma_ptn(ngay_str: str | None = None) -> str:
    return _generate_seq_code(PhieuTiepNhan.maPTN, "PTN", digits=4)


def generate_ma_psc(ngay_dt: datetime | None = None) -> str:
    return _generate_seq_code(PhieuSuaChua.maPsc, "PSC", digits=4)


def generate_ma_kh() -> str:
    return _generate_seq_code(KhachHang.maKH, "KH", digits=4)


def get_max_xe_moi_ngay() -> int:
    qd = QuyDinh.query.filter_by(maQd="QD_MAX_XE", trangThai="Đang áp dụng").first()
    if qd and str(qd.giaTri).strip().isdigit():
        return int(qd.giaTri)
    return 30


def kiem_tra_co_the_lap_psc(ma_ptn: str) -> tuple[bool, str, str | None, str | None]:
    """
    Kiểm tra một PTN có được phép tạo thêm PSC mới hay không.
    Trả về: (cho_phep, thong_bao_loi, ma_psc_cu, ma_hd_cu)
    """
    ma = (ma_ptn or "").strip().upper()
    ptn = db.session.get(PhieuTiepNhan, ma)
    if not ptn:
        return False, "Không tìm thấy phiếu tiếp nhận.", None, None

    psc_cu = (
        PhieuSuaChua.query.filter_by(maPTN=ptn.maPTN)
        .order_by(desc(PhieuSuaChua.ngaySuaChua))
        .first()
    )
    hd_cu = (
        HoaDon.query.join(PhieuSuaChua, PhieuSuaChua.maPsc == HoaDon.maPsc)
        .filter(PhieuSuaChua.maPTN == ptn.maPTN)
        .first()
    )

    if hd_cu or ptn.trangThai in TRANG_THAI_PTN_DA_DONG:
        ma_hd_txt = f" (Hóa đơn {hd_cu.maHD})" if hd_cu else ""
        return (
            False,
            f"Phiếu tiếp nhận {ptn.maPTN} đã hoàn tất thanh toán{ma_hd_txt}, không thể lập thêm phiếu sửa chữa.",
            psc_cu.maPsc if psc_cu else None,
            hd_cu.maHD if hd_cu else None,
        )

    if psc_cu:
        return (
            False,
            f"Phiếu tiếp nhận {ptn.maPTN} đã có phiếu sửa chữa {psc_cu.maPsc} ({psc_cu.trangThai}). "
            f"Vui lòng cập nhật trạng thái bên dưới thay vì tạo phiếu mới.",
            psc_cu.maPsc,
            None,
        )

    if ptn.trangThai in (TT_CHO_THANH_TOAN, "Đã hủy"):
        return (
            False,
            f"Phiếu tiếp nhận {ptn.maPTN} đang ở trạng thái '{ptn.trangThai}', không thể lập thêm phiếu sửa chữa.",
            None,
            None,
        )

    return True, "", None, None


def kiem_tra_cap_nhat_trang_thai(
    ma_ptn: str, ma_psc: str | None, trang_thai_moi: str
) -> tuple[bool, str]:
    """Chặn tự chuyển sang 'Đã hoàn tất' không qua thanh toán và chặn sửa phiếu đã thanh toán."""
    tt_moi = (trang_thai_moi or "").strip()
    if tt_moi == TT_HOAN_TAT:
        return (
            False,
            f"Không thể chọn '{TT_HOAN_TAT}' thủ công. Hãy chuyển sang '{TT_CHO_THANH_TOAN}' rồi lập hóa đơn tại mục Thanh toán.",
        )
    if tt_moi not in TRANG_THAI_SUA_CHUA_HOP_LE:
        return False, f"Trạng thái '{tt_moi}' không hợp lệ."

    ptn = db.session.get(PhieuTiepNhan, (ma_ptn or "").strip().upper()) if ma_ptn else None
    if ptn and ptn.trangThai in TRANG_THAI_PTN_DA_DONG:
        return False, f"Phiếu tiếp nhận {ptn.maPTN} đã hoàn tất thanh toán, không thể thay đổi trạng thái."

    if ma_psc:
        psc = db.session.get(PhieuSuaChua, ma_psc.strip().upper())
        if not psc:
            return False, "Không tìm thấy phiếu sửa chữa."
        if psc.trangThai in TRANG_THAI_PTN_DA_DONG or HoaDon.query.filter_by(maPsc=psc.maPsc).first():
            return False, f"Phiếu sửa chữa {psc.maPsc} đã thanh toán, không thể thay đổi trạng thái."

    return True, ""


def ds_ma_ptn_cho_sua_chua() -> list[str]:
    """Chỉ gợi ý các PTN chưa hoàn tất/chưa thanh toán và chưa có PSC."""
    ptn_da_co_psc = db.session.query(PhieuSuaChua.maPTN)
    rows = (
        PhieuTiepNhan.query.filter(
            PhieuTiepNhan.trangThai.notin_(TRANG_THAI_PTN_DA_DONG + (TT_CHO_THANH_TOAN, "Đã hủy")),
            PhieuTiepNhan.maPTN.notin_(ptn_da_co_psc),
        )
        .order_by(desc(PhieuTiepNhan.maPTN))
        .all()
    )
    return [r.maPTN for r in rows]


def phieu_tiep_nhan_to_view(ptn: PhieuTiepNhan | None) -> dict | None:
    if not ptn:
        return None
    xe = ptn.xe
    kh = xe.khach_hang if xe else None
    lx = xe.loai_xe if xe else None
    return {
        "id": ptn.maPTN,
        "ma_ptn": ptn.maPTN,
        "ten_khach": kh.hoTen if kh else "",
        "bien_so": ptn.bienSoXe,
        "loai_xe": lx.tenLoaiXe if lx else "",
        "ngay_nhan": ptn.ngayTiepNhan.strftime("%d/%m/%Y") if ptn.ngayTiepNhan else "",
        "mo_ta_loi": ptn.moTaTinhTrang,
        "trang_thai": ptn.trangThai,
    }


def tinh_tong_tien_psc(psc: PhieuSuaChua) -> Decimal:
    tong_cong = sum(
        (Decimal(ct.tienCongThucTe or 0) for ct in psc.ds_chi_tiet_sua_chua),
        Decimal("0"),
    )
    tong_lk = sum(
        (Decimal(lk.thanhTien or 0) for lk in psc.ds_chi_tiet_linh_kien),
        Decimal("0"),
    )
    return tong_cong + tong_lk


def phieu_sua_chua_to_view(psc: PhieuSuaChua) -> dict:
    ptn = psc.phieu_tiep_nhan
    hd = HoaDon.query.filter_by(maPsc=psc.maPsc).first()
    return {
        "id": psc.maPsc,
        "ma_psc": psc.maPsc,
        "phieu_tiep_nhan_id": psc.maPTN,
        "ma_ptn": psc.maPTN,
        "bien_so": ptn.bienSoXe if ptn else "",
        "ngay_lap": psc.ngaySuaChua.strftime("%d/%m/%Y") if psc.ngaySuaChua else "",
        "tong_tien": tinh_tong_tien_psc(psc),
        "trang_thai": psc.trangThai,
        "ghi_chu": psc.ghiChu or "",
        "da_thanh_toan": hd is not None,
        "ma_hd": hd.maHD if hd else None,
    }


def dem_xe_theo_ngay(ngay_nhan: str) -> int:
    ngay_date = parse_ngay(ngay_nhan).date()
    return (
        PhieuTiepNhan.query.filter(
            func.date(PhieuTiepNhan.ngayTiepNhan) == ngay_date
        ).count()
    )


def kiem_tra_xe_chua_hoan_tat(
    bien_so: str, ds_trang_thai_chua_xong: tuple
) -> PhieuTiepNhan | None:
    if not bien_so:
        return None
    bs = " ".join(bien_so.upper().split())
    return (
        PhieuTiepNhan.query.filter(
            PhieuTiepNhan.bienSoXe == bs,
            PhieuTiepNhan.trangThai.in_(ds_trang_thai_chua_xong),
        ).first()
    )


def tim_loai_xe(ten_loai_xe: str) -> LoaiXe:
    key = (ten_loai_xe or "").strip().lower()
    ds = LoaiXe.query.all()
    for lx in ds:
        if lx.tenLoaiXe.strip().lower() == key:
            return lx
    if ds:
        return ds[0]
    raise RuntimeError("Chưa có dữ liệu trong bảng LoaiXe.")


def them_phieu_tiep_nhan(
    ten_khach, bien_so, loai_xe_ten, ngay_nhan, mo_ta_loi, ma_le_tan=None
):
    bs_clean = " ".join(bien_so.upper().split())
    ten_khach_clean = ten_khach.strip()
    mo_ta_clean = mo_ta_loi.strip()
    loai_xe = tim_loai_xe(loai_xe_ten)
    ma_lt = ma_le_tan or get_ma_nv_mac_dinh(RoleEnum.LeTan)

    dt_date = parse_ngay(ngay_nhan).date()
    ngay_gio_tiep_nhan = datetime.combine(dt_date, datetime.now().time())

    for _ in range(3):
        try:
            xe = db.session.get(Xe, bs_clean)
            if not xe:
                kh = KhachHang(maKH=generate_ma_kh(), hoTen=ten_khach_clean)
                db.session.add(kh)
                db.session.flush()

                xe = Xe(
                    bienSoXe=bs_clean,
                    maKH=kh.maKH,
                    maLoaiXe=loai_xe.maLoaiXe,
                )
                db.session.add(xe)
                db.session.flush()
            else:
                if xe.khach_hang and ten_khach_clean:
                    xe.khach_hang.hoTen = ten_khach_clean
                xe.maLoaiXe = loai_xe.maLoaiXe

            ma_ptn = generate_ma_ptn(ngay_nhan)
            phieu = PhieuTiepNhan(
                maPTN=ma_ptn,
                ngayTiepNhan=ngay_gio_tiep_nhan,
                moTaTinhTrang=mo_ta_clean,
                bienSoXe=xe.bienSoXe,
                maLeTan=ma_lt,
                trangThai=TT_CHO_SUA,
            )
            db.session.add(phieu)
            db.session.commit()
            return phieu
        except IntegrityError:
            db.session.rollback()

    raise RuntimeError("Không thể sinh mã phiếu tiếp nhận duy nhất, vui lòng thử lại.")


def get_phieu_tiep_nhan_by_ma(ma_ptn: str) -> PhieuTiepNhan | None:
    if not ma_ptn:
        return None
    return db.session.get(PhieuTiepNhan, ma_ptn.strip().upper())


def get_phieu_tiep_nhan_by_tu_khoa(tu_khoa: str) -> PhieuTiepNhan | None:
    if not tu_khoa:
        return None
    kw = tu_khoa.strip().upper()
    by_ma = (
        PhieuTiepNhan.query.filter(PhieuTiepNhan.maPTN == kw)
        .order_by(desc(PhieuTiepNhan.ngayTiepNhan))
        .first()
    )
    if by_ma:
        return by_ma

    return (
        PhieuTiepNhan.query.filter(PhieuTiepNhan.bienSoXe.ilike(f"%{kw}%"))
        .order_by(desc(PhieuTiepNhan.ngayTiepNhan))
        .first()
    )


def load_nhan_xe_theo_ngay(
    ngay_nhan: str = None,
    tu_khoa: str = "",
    tat_ca: bool = False,
    an_da_hoan_tat: bool = True,
) -> list[dict]:
    query = PhieuTiepNhan.query

    if tu_khoa:
        kw = tu_khoa.strip().upper()
        query = query.filter(
            (PhieuTiepNhan.maPTN.ilike(f"%{kw}%"))
            | (PhieuTiepNhan.bienSoXe.ilike(f"%{kw}%"))
        )
    elif not tat_ca:
        if ngay_nhan:
            ngay_date = parse_ngay(ngay_nhan).date()
            query = query.filter(func.date(PhieuTiepNhan.ngayTiepNhan) == ngay_date)
        if an_da_hoan_tat:
            query = query.filter(PhieuTiepNhan.trangThai.notin_(TRANG_THAI_PTN_DA_DONG))

    rows = query.order_by(desc(PhieuTiepNhan.ngayTiepNhan)).all()
    return [phieu_tiep_nhan_to_view(r) for r in rows]


def get_ds_goi_y_tra_cuu(
    include_ma: bool = True, chi_chua_hoan_tat: bool = False
) -> list[str]:
    cols = (
        (PhieuTiepNhan.maPTN, PhieuTiepNhan.bienSoXe)
        if include_ma
        else (PhieuTiepNhan.bienSoXe,)
    )
    query = db.session.query(*cols)
    if chi_chua_hoan_tat:
        query = query.filter(PhieuTiepNhan.trangThai.notin_(TRANG_THAI_PTN_DA_DONG))
    rows = query.order_by(desc(PhieuTiepNhan.ngayTiepNhan)).all()
    seen = set()
    result = []
    for row in rows:
        for val in row:
            text = (val or "").strip()
            key = text.upper()
            if key and key not in seen:
                seen.add(key)
                result.append(text)
    return result


def load_danh_muc_loi() -> list[DanhMucLoi]:
    return DanhMucLoi.query.filter_by(trangThai="Đang áp dụng").all()
def load_danh_muc_loi_for_ui() -> list[dict]:
    result = []
    for loi in load_danh_muc_loi():
        # Tự dò tên cột tiền công mặc định trong models.py
        tien_cong = getattr(loi, "tienCongMacDinh", None)
        if tien_cong is None:
            tien_cong = getattr(loi, "tienCong", None)
        if tien_cong is None:
            tien_cong = getattr(loi, "donGiaCong", 0)

        result.append(
            {
                "ma_loi": loi.maLoi,
                "ten_loi": loi.tenLoi,
                "tien_cong_mac_dinh": float(tien_cong or 0),
            }
        )
    return result

def load_linh_kien() -> list[LinhKien]:
    return LinhKien.query.filter_by(trangThai="Đang sử dụng").all()


def load_linh_kien_for_ui() -> list[dict]:
    ds_loi = load_danh_muc_loi()
    loi_by_ma = {l.maLoi: l for l in ds_loi}
    default_loi = ds_loi[0] if ds_loi else None

    result = []
    for lk in load_linh_kien():
        ma_loi = None
        for prefix, ml in PREFIX_TO_MA_LOI.items():
            if lk.maLK.startswith(prefix):
                ma_loi = ml
                break
        loi = loi_by_ma.get(ma_loi) or default_loi
        result.append(
            {
                "id": lk.maLK,
                "category_id": loi.maLoi if loi else "",
                "hang_muc": loi.tenLoi if loi else "Khác",
                "ten_linh_kien": lk.tenLK,
                "don_vi_tinh": lk.donViTinh,
                "don_gia": float(lk.donGia or 0),
                "so_luong_ton_kho": int(lk.soLuongTon or 0),
            }
        )
    return result


def load_phieu_sua_chua_by_tu_khoa(tu_khoa: str) -> list[dict]:
    if not tu_khoa:
        return []
    kw = tu_khoa.strip().upper()
    by_ma = (
        PhieuSuaChua.query.filter(PhieuSuaChua.maPTN == kw)
        .order_by(desc(PhieuSuaChua.ngaySuaChua))
        .all()
    )
    if by_ma:
        return [phieu_sua_chua_to_view(p) for p in by_ma]

    rows = (
        PhieuSuaChua.query.join(
            PhieuTiepNhan, PhieuSuaChua.maPTN == PhieuTiepNhan.maPTN
        )
        .filter(PhieuTiepNhan.bienSoXe.ilike(f"%{kw}%"))
        .order_by(desc(PhieuSuaChua.ngaySuaChua))
        .all()
    )
    return [phieu_sua_chua_to_view(p) for p in rows]


def _tim_loi_theo_ten(ten_hang_muc: str, ds_loi: list[DanhMucLoi]) -> DanhMucLoi:
    key = (ten_hang_muc or "").strip().lower()
    for loi in ds_loi:
        if loi.tenLoi.strip().lower() == key:
            return loi
    if ds_loi:
        return ds_loi[0]
    raise RuntimeError("Chưa có dữ liệu trong bảng DanhMucLoi.")


def luu_phieu_sua_chua(
    ma_ptn: str, ds_chi_tiet: list[dict], ghi_chu: str = "", ma_ktv: str = None
):
    try:
        cho_phep, ly_do, _, _ = kiem_tra_co_the_lap_psc(ma_ptn)
        if not cho_phep:
            return False, ly_do

        ptn = get_phieu_tiep_nhan_by_ma(ma_ptn)

        ds_loi = load_danh_muc_loi()
        if not ds_loi:
            return False, "Chưa có danh mục lỗi trong CSDL."

        ma_ktv_dung = ma_ktv or get_ma_nv_mac_dinh(RoleEnum.KyThuatVien)

        lk_tong_sl: dict[str, int] = {}
        for item in ds_chi_tiet:
            ma_lk = (item.get("ma_lk") or "").strip()
            sl = int(item.get("so_luong") or 0)
            if ma_lk and sl > 0:
                lk_tong_sl[ma_lk] = lk_tong_sl.get(ma_lk, 0) + sl

        lk_map: dict[str, LinhKien] = {}
        for ma_lk, tong_sl in lk_tong_sl.items():
            lk = db.session.get(LinhKien, ma_lk)
            # [UC5 - SỬA] Chặn dùng linh kiện đã ngừng sử dụng (trang mở từ trước)
            if lk and lk.trangThai != LK_DANG_DUNG:
                return False, f"Linh kiện '{lk.tenLK}' đã ngừng sử dụng."
            if not lk or lk.soLuongTon <= 0 or tong_sl > lk.soLuongTon:
                ten = lk.tenLK if lk else ma_lk
                return (
                    False,
                    f"Linh kiện '{ten}' đã hết hoặc không đủ tồn kho (cần {tong_sl}, còn {lk.soLuongTon if lk else 0}).",
                )
            lk_map[ma_lk] = lk

        # 1. Lưu PhieuSuaChua
        now = datetime.now()
        ma_psc = generate_ma_psc(now)
        psc = PhieuSuaChua(
            maPsc=ma_psc,
            maPTN=ptn.maPTN,
            maKTV=ma_ktv_dung,
            ngaySuaChua=now,
            trangThai=TT_DANG_SUA,
            ghiChu=(ghi_chu or "").strip() or None,
        )
        db.session.add(psc)
        db.session.flush()

        # 2. Lưu ChiTietSuaChua (hạng mục lỗi + tiền công thực tế)
        for idx, item in enumerate(ds_chi_tiet, start=1):
            loi = _tim_loi_theo_ten(item.get("hang_muc", ""), ds_loi)
            ma_lk = (item.get("ma_lk") or "").strip()
            lk = lk_map.get(ma_lk)
            tien_cong = to_decimal(item.get("tien_cong", 0))
            noi_dung = f"{loi.tenLoi} ({lk.tenLK})" if lk else loi.tenLoi

            ct_sc = ChiTietSuaChua(
                maChiTietSC=f"CT{ma_psc[3:]}_{idx:02d}",
                maPsc=psc.maPsc,
                maLoi=loi.maLoi,
                noiDungSuaChua=noi_dung,
                tienCongThucTe=tien_cong,
            )
            db.session.add(ct_sc)

        # 3. Lưu ChiTietLinhKien và trừ tồn kho LinhKien
        for ma_lk, tong_sl in lk_tong_sl.items():
            lk = lk_map[ma_lk]
            don_gia = Decimal(lk.donGia)
            thanh_tien = don_gia * Decimal(tong_sl)

            ct_lk = ChiTietLinhKien(
                maPsc=psc.maPsc,
                maLK=lk.maLK,
                soLuong=tong_sl,
                donGiaTaiThoiDiem=don_gia,
                thanhTien=thanh_tien,
            )
            lk.soLuongTon -= tong_sl
            db.session.add(ct_lk)

        # 4. Đổi trạng thái phiếu tiếp nhận sang Đang sửa chữa
        ptn.trangThai = TT_DANG_SUA

        db.session.commit()
        return True, f"Lập phiếu sửa chữa {psc.maPsc} thành công!"
    except Exception as e:
        db.session.rollback()
        return False, f"Lỗi khi lưu phiếu sửa chữa: {e}"


def cap_nhat_trang_thai_2_phieu(
    trang_thai_moi: str, ma_ptn: str = None, bien_so: str = None, ma_psc: str = None
) -> tuple[bool, str]:
    tt = (trang_thai_moi or "").strip()

    psc = db.session.get(PhieuSuaChua, ma_psc.strip().upper()) if ma_psc else None
    ptn = get_phieu_tiep_nhan_by_ma(ma_ptn) if ma_ptn else None
    if not ptn and psc:
        ptn = db.session.get(PhieuTiepNhan, psc.maPTN)
    if not ptn and bien_so:
        ptn = get_phieu_tiep_nhan_by_tu_khoa(bien_so)
    if not psc and ptn:
        psc = (
            PhieuSuaChua.query.filter_by(maPTN=ptn.maPTN)
            .order_by(desc(PhieuSuaChua.ngaySuaChua))
            .first()
        )

    if not ptn and not psc:
        return False, "Không tìm thấy phiếu tiếp nhận hoặc phiếu sửa chữa cần cập nhật."

    ok, err = kiem_tra_cap_nhat_trang_thai(
        ptn.maPTN if ptn else "",
        psc.maPsc if psc else None,
        tt,
    )
    if not ok:
        return False, err

    if tt == TT_CHO_THANH_TOAN and not psc:
        return (
            False,
            f"Phiếu tiếp nhận {ptn.maPTN} chưa có phiếu sửa chữa, không thể chuyển sang '{TT_CHO_THANH_TOAN}'.",
        )

    if ptn:
        ptn.trangThai = tt
    if psc:
        psc.trangThai = tt

    db.session.commit()
    return True, f"Đã cập nhật trạng thái sang '{tt}'."


# ==============================================================================
# 6. UC04: THỐNG KÊ & BÁO CÁO (THEO CHUẨN GROUP_BY / EXTRACT CỦA THẦY)
# ==============================================================================
def generate_ma_bao_cao() -> str:
    return _generate_seq_code(BaoCaoThongKe.maBaoCao, "BC", digits=4)


def thong_ke_tong_quan(tu_ngay: date, den_ngay: date) -> dict:
    so_luot_tiep_nhan = (
        PhieuTiepNhan.query.filter(
            func.date(PhieuTiepNhan.ngayTiepNhan) >= tu_ngay,
            func.date(PhieuTiepNhan.ngayTiepNhan) <= den_ngay,
        ).count()
    )

    so_phieu_sua = (
        PhieuSuaChua.query.filter(
            func.date(PhieuSuaChua.ngaySuaChua) >= tu_ngay,
            func.date(PhieuSuaChua.ngaySuaChua) <= den_ngay,
        ).count()
    )

    hd_stats = (
        db.session.query(
            func.count(HoaDon.maHD),
            func.coalesce(func.sum(HoaDon.tongTienTruocThue), 0),
            func.coalesce(func.sum(HoaDon.tienVAT), 0),
            func.coalesce(func.sum(HoaDon.tongTienThanhToan), 0),
        )
        .filter(
            HoaDon.trangThai == "Đã thanh toán",
            func.date(HoaDon.ngayLap) >= tu_ngay,
            func.date(HoaDon.ngayLap) <= den_ngay,
        )
        .first()
    )

    return {
        "so_luot_tiep_nhan": int(so_luot_tiep_nhan or 0),
        "so_phieu_sua": int(so_phieu_sua or 0),
        "so_hoa_don": int(hd_stats[0] or 0),
        "doanh_thu_truoc_thue": float(hd_stats[1] or 0),
        "tong_vat": float(hd_stats[2] or 0),
        "tong_doanh_thu": float(hd_stats[3] or 0),
    }


def stats_doanh_thu_theo_ky(nam: int = None, period: str = "month") -> list[dict]:
    """Thống kê doanh thu theo tháng ('month') hoặc quý ('quarter') trong năm."""
    nam_loc = nam or datetime.now().year
    ky_hop_le = "quarter" if period == "quarter" else "month"
    period_expr = func.extract(ky_hop_le, HoaDon.ngayLap)

    rows = (
        db.session.query(
            period_expr,
            func.count(HoaDon.maHD),
            func.coalesce(func.sum(HoaDon.tongTienTruocThue), 0),
            func.coalesce(func.sum(HoaDon.tienVAT), 0),
            func.coalesce(func.sum(HoaDon.tongTienThanhToan), 0),
        )
        .filter(
            HoaDon.trangThai == "Đã thanh toán",
            func.extract("year", HoaDon.ngayLap) == nam_loc,
        )
        .group_by(period_expr)
        .order_by(period_expr)
        .all()
    )

    data_map = {
        int(r[0]): {
            "so_hoa_don": int(r[1] or 0),
            "truoc_thue": float(r[2] or 0),
            "vat": float(r[3] or 0),
            "doanh_thu": float(r[4] or 0),
        }
        for r in rows
        if r[0] is not None
    }

    max_ky = 4 if ky_hop_le == "quarter" else 12
    nhan = "Quý" if ky_hop_le == "quarter" else "Tháng"
    ket_qua = []
    for ky in range(1, max_ky + 1):
        item = data_map.get(
            ky, {"so_hoa_don": 0, "truoc_thue": 0.0, "vat": 0.0, "doanh_thu": 0.0}
        )
        ket_qua.append({"ky": ky, "nhan": f"{nhan} {ky}", **item})
    return ket_qua


def stats_ty_le_loai_xe(tu_ngay: date, den_ngay: date) -> list[dict]:
    """Thống kê số lượt tiếp nhận và tỷ lệ % theo từng Loại xe."""
    rows = (
        db.session.query(
            LoaiXe.maLoaiXe,
            LoaiXe.tenLoaiXe,
            func.count(PhieuTiepNhan.maPTN),
        )
        .join(Xe, Xe.maLoaiXe == LoaiXe.maLoaiXe, isouter=True)
        .join(
            PhieuTiepNhan,
            (PhieuTiepNhan.bienSoXe == Xe.bienSoXe)
            & (func.date(PhieuTiepNhan.ngayTiepNhan) >= tu_ngay)
            & (func.date(PhieuTiepNhan.ngayTiepNhan) <= den_ngay),
            isouter=True,
        )
        .group_by(LoaiXe.maLoaiXe, LoaiXe.tenLoaiXe)
        .order_by(desc(func.count(PhieuTiepNhan.maPTN)))
        .all()
    )

    tong_luot = sum(int(r[2] or 0) for r in rows)
    ket_qua = []
    for ma_lx, ten_lx, so_luot in rows:
        sl = int(so_luot or 0)
        ty_le = round((sl * 100.0 / tong_luot), 2) if tong_luot > 0 else 0.0
        ket_qua.append(
            {
                "ma_loai_xe": ma_lx,
                "ten_loai_xe": ten_lx,
                "so_luot": sl,
                "ty_le": ty_le,
            }
        )
    return ket_qua


def stats_tan_suat_loi(tu_ngay: date, den_ngay: date) -> list[dict]:
    """Thống kê tần suất lỗi thường gặp và tổng tiền công theo DanhMucLoi."""
    rows = (
        db.session.query(
            DanhMucLoi.maLoi,
            DanhMucLoi.tenLoi,
            func.count(ChiTietSuaChua.maChiTietSC),
            func.coalesce(func.sum(ChiTietSuaChua.tienCongThucTe), 0),
        )
        .join(ChiTietSuaChua, ChiTietSuaChua.maLoi == DanhMucLoi.maLoi)
        .join(PhieuSuaChua, PhieuSuaChua.maPsc == ChiTietSuaChua.maPsc)
        .filter(
            func.date(PhieuSuaChua.ngaySuaChua) >= tu_ngay,
            func.date(PhieuSuaChua.ngaySuaChua) <= den_ngay,
        )
        .group_by(DanhMucLoi.maLoi, DanhMucLoi.tenLoi)
        .order_by(desc(func.count(ChiTietSuaChua.maChiTietSC)))
        .all()
    )

    tong_lan = sum(int(r[2] or 0) for r in rows)
    ket_qua = []
    for ma_loi, ten_loi, so_lan, tong_cong in rows:
        sl = int(so_lan or 0)
        ty_le = round((sl * 100.0 / tong_lan), 2) if tong_lan > 0 else 0.0
        ket_qua.append(
            {
                "ma_loi": ma_loi,
                "ten_loi": ten_loi,
                "so_lan": sl,
                "ty_le": ty_le,
                "tong_tien_cong": float(tong_cong or 0),
            }
        )
    return ket_qua


def stats_linh_kien_tieu_thu(tu_ngay: date, den_ngay: date, limit: int = 10) -> list[dict]:
    """Thống kê top linh kiện sử dụng nhiều nhất trong kỳ."""
    rows = (
        db.session.query(
            LinhKien.maLK,
            LinhKien.tenLK,
            LinhKien.donViTinh,
            func.coalesce(func.sum(ChiTietLinhKien.soLuong), 0),
            func.coalesce(func.sum(ChiTietLinhKien.thanhTien), 0),
            LinhKien.soLuongTon,
        )
        .join(ChiTietLinhKien, ChiTietLinhKien.maLK == LinhKien.maLK)
        .join(PhieuSuaChua, PhieuSuaChua.maPsc == ChiTietLinhKien.maPsc)
        .filter(
            func.date(PhieuSuaChua.ngaySuaChua) >= tu_ngay,
            func.date(PhieuSuaChua.ngaySuaChua) <= den_ngay,
        )
        .group_by(LinhKien.maLK, LinhKien.tenLK, LinhKien.donViTinh, LinhKien.soLuongTon)
        .order_by(desc(func.sum(ChiTietLinhKien.soLuong)))
        .limit(limit)
        .all()
    )

    return [
        {
            "ma_lk": r[0],
            "ten_lk": r[1],
            "don_vi_tinh": r[2],
            "so_luong_dung": int(r[3] or 0),
            "tong_tien": float(r[4] or 0),
            "ton_hien_tai": int(r[5] or 0),
        }
        for r in rows
    ]


def luu_bao_cao_thong_ke(
    loai_bao_cao: str, tu_ngay: date, den_ngay: date, du_lieu: dict, ma_quan_ly: str = None
) -> BaoCaoThongKe:
    ma_ql = ma_quan_ly or get_ma_nv_mac_dinh(RoleEnum.QuanLy)
    bc = BaoCaoThongKe(
        maBaoCao=generate_ma_bao_cao(),
        maQuanLy=ma_ql,
        loaiBaoCao=loai_bao_cao.strip(),
        tuNgay=tu_ngay,
        denNgay=den_ngay,
        ngayTao=datetime.now(),
        duLieuKetQua=json.dumps(du_lieu, ensure_ascii=False),
    )
    db.session.add(bc)
    db.session.commit()
    return bc


def load_lich_su_bao_cao(limit: int = 10) -> list[dict]:
    rows = (
        BaoCaoThongKe.query.order_by(desc(BaoCaoThongKe.ngayTao))
        .limit(limit)
        .all()
    )
    return [
        {
            "ma_bao_cao": r.maBaoCao,
            "loai_bao_cao": r.loaiBaoCao,
            "nguoi_tao": r.quan_ly.hoTen if r.quan_ly else r.maQuanLy,
            "tu_ngay": r.tuNgay.strftime("%d/%m/%Y") if r.tuNgay else "",
            "den_ngay": r.denNgay.strftime("%d/%m/%Y") if r.denNgay else "",
            "ngay_tao": r.ngayTao.strftime("%d/%m/%Y %H:%M") if r.ngayTao else "",
        }
        for r in rows
    ]


# ==============================================================================
# 7. UC03: THANH TOÁN & LẬP HÓA ĐƠN
# ==============================================================================
def generate_ma_hd() -> str:
    return _generate_seq_code(HoaDon.maHD, "HD", digits=4)


def _lay_thong_tin_xe_khach(ptn: PhieuTiepNhan | None) -> dict:
    if not ptn:
        return {"ten_khach": "-", "bien_so": "-", "loai_xe": "-"}
    xe = db.session.get(Xe, ptn.bienSoXe)
    kh = db.session.get(KhachHang, xe.maKH) if xe else None
    lx = db.session.get(LoaiXe, xe.maLoaiXe) if xe else None
    return {
        "ten_khach": kh.hoTen if kh else "-",
        "bien_so": ptn.bienSoXe,
        "loai_xe": lx.tenLoaiXe if lx else "-",
    }


def _tinh_chi_tiet_psc(psc: PhieuSuaChua) -> dict:
    """Tính lại chi tiết tiền công, linh kiện và tổng trước thuế trực tiếp từ CSDL."""
    rows_cong = (
        db.session.query(ChiTietSuaChua, DanhMucLoi.tenLoi)
        .outerjoin(DanhMucLoi, DanhMucLoi.maLoi == ChiTietSuaChua.maLoi)
        .filter(ChiTietSuaChua.maPsc == psc.maPsc)
        .all()
    )
    ds_cong = []
    tong_cong = Decimal("0")
    for ct, ten_loi in rows_cong:
        tien = Decimal(ct.tienCongThucTe or 0)
        tong_cong += tien
        ds_cong.append(
            {
                "ma_ct": ct.maChiTietSC,
                "ten_loi": ten_loi or "-",
                "noi_dung": ct.noiDungSuaChua or (ten_loi or "-"),
                "tien_cong": float(tien),
            }
        )

    rows_lk = (
        db.session.query(ChiTietLinhKien, LinhKien.tenLK, LinhKien.donViTinh)
        .outerjoin(LinhKien, LinhKien.maLK == ChiTietLinhKien.maLK)
        .filter(ChiTietLinhKien.maPsc == psc.maPsc)
        .all()
    )
    ds_linh_kien = []
    tong_lk = Decimal("0")
    for ct_lk, ten_lk, dvt in rows_lk:
        don_gia = Decimal(ct_lk.donGiaTaiThoiDiem or 0)
        thanh_tien = Decimal(ct_lk.thanhTien or 0)
        tong_lk += thanh_tien
        ds_linh_kien.append(
            {
                "ma_lk": ct_lk.maLK,
                "ten_lk": ten_lk or ct_lk.maLK,
                "don_vi_tinh": dvt or "Cái",
                "so_luong": int(ct_lk.soLuong or 0),
                "don_gia": float(don_gia),
                "thanh_tien": float(thanh_tien),
            }
        )

    tong_truoc_thue = tong_cong + tong_lk
    return {
        "ds_cong": ds_cong,
        "ds_linh_kien": ds_linh_kien,
        "tong_tien_cong": float(tong_cong),
        "tong_tien_linh_kien": float(tong_lk),
        "tong_truoc_thue": float(tong_truoc_thue),
        "_tong_truoc_thue_dec": tong_truoc_thue,
    }


def load_ds_psc_cho_thanh_toan(tu_khoa: str = "") -> list[dict]:
    """Chỉ lấy phiếu sửa chữa đã chuyển sang 'Đã sửa xong - Chờ thanh toán' và chưa có hóa đơn."""
    kw = (tu_khoa or "").strip().lower()
    ds_psc = (
        PhieuSuaChua.query.outerjoin(HoaDon, HoaDon.maPsc == PhieuSuaChua.maPsc)
        .filter(
            HoaDon.maHD.is_(None),
            PhieuSuaChua.trangThai == TT_CHO_THANH_TOAN,
        )
        .order_by(desc(PhieuSuaChua.ngaySuaChua))
        .all()
    )

    ket_qua = []
    for psc in ds_psc:
        ptn = db.session.get(PhieuTiepNhan, psc.maPTN)
        info = _lay_thong_tin_xe_khach(ptn)
        if kw:
            haystack = f"{psc.maPsc} {psc.maPTN} {info['bien_so']} {info['ten_khach']}".lower()
            if kw not in haystack:
                continue

        chi_tiet = _tinh_chi_tiet_psc(psc)
        ket_qua.append(
            {
                "ma_psc": psc.maPsc,
                "ma_ptn": psc.maPTN,
                "bien_so": info["bien_so"],
                "ten_khach": info["ten_khach"],
                "loai_xe": info["loai_xe"],
                "ngay_sua": psc.ngaySuaChua.strftime("%d/%m/%Y %H:%M") if psc.ngaySuaChua else "",
                "trang_thai": psc.trangThai,
                "tong_truoc_thue": chi_tiet["tong_truoc_thue"],
            }
        )

    return ket_qua


def get_chi_tiet_thanh_toan(ma_psc: str) -> dict | None:
    psc = db.session.get(PhieuSuaChua, (ma_psc or "").strip().upper())
    if not psc:
        return None
    ptn = db.session.get(PhieuTiepNhan, psc.maPTN)
    info = _lay_thong_tin_xe_khach(ptn)
    ct = _tinh_chi_tiet_psc(psc)
    hd = HoaDon.query.filter_by(maPsc=psc.maPsc).first()

    return {
        "ma_psc": psc.maPsc,
        "ma_ptn": psc.maPTN,
        "ngay_sua": psc.ngaySuaChua.strftime("%d/%m/%Y %H:%M") if psc.ngaySuaChua else "",
        "trang_thai": psc.trangThai,
        "ghi_chu": psc.ghiChu or "",
        "bien_so": info["bien_so"],
        "ten_khach": info["ten_khach"],
        "loai_xe": info["loai_xe"],
        "ds_cong": ct["ds_cong"],
        "ds_linh_kien": ct["ds_linh_kien"],
        "tong_tien_cong": ct["tong_tien_cong"],
        "tong_tien_linh_kien": ct["tong_tien_linh_kien"],
        "tong_truoc_thue": ct["tong_truoc_thue"],
        "da_thanh_toan": hd is not None,
        "duoc_thanh_toan": (hd is None) and (psc.trangThai == TT_CHO_THANH_TOAN),
        "ma_hd": hd.maHD if hd else None,
    }


def get_chi_tiet_hoa_don(ma_hd: str) -> dict | None:
    hd = db.session.get(HoaDon, (ma_hd or "").strip().upper())
    if not hd:
        return None
    psc = db.session.get(PhieuSuaChua, hd.maPsc)
    ptn = db.session.get(PhieuTiepNhan, psc.maPTN) if psc else None
    info = _lay_thong_tin_xe_khach(ptn)
    ct = (
        _tinh_chi_tiet_psc(psc)
        if psc
        else {
            "ds_cong": [],
            "ds_linh_kien": [],
            "tong_tien_cong": 0.0,
            "tong_tien_linh_kien": 0.0,
        }
    )
    tn = db.session.get(NhanVien, hd.maThuNgan)

    return {
        "ma_hd": hd.maHD,
        "ma_psc": hd.maPsc,
        "ma_ptn": psc.maPTN if psc else "-",
        "thu_ngan": tn.hoTen if tn else hd.maThuNgan,
        "ngay_lap": hd.ngayLap.strftime("%d/%m/%Y %H:%M") if hd.ngayLap else "",
        "bien_so": info["bien_so"],
        "ten_khach": info["ten_khach"],
        "loai_xe": info["loai_xe"],
        "ds_cong": ct["ds_cong"],
        "ds_linh_kien": ct["ds_linh_kien"],
        "tong_tien_cong": ct["tong_tien_cong"],
        "tong_tien_linh_kien": ct["tong_tien_linh_kien"],
        "tong_truoc_thue": float(hd.tongTienTruocThue or 0),
        "ty_le_vat": float(hd.tyLeVAT or 0),
        "tien_vat": float(hd.tienVAT or 0),
        "tong_thanh_toan": float(hd.tongTienThanhToan or 0),
        "phuong_thuc": hd.phuongThucThanhToan,
        "tien_khach_dua": float(hd.tienKhachDua or 0),
        "tien_thua": float(hd.tienThua or 0),
        "trang_thai": hd.trangThai,
    }


def lap_hoa_don(
    ma_psc: str,
    phuong_thuc: str,
    tien_khach_dua_raw,
    ty_le_vat_raw=10,
    ma_thu_ngan: str = None,
) -> tuple[bool, str, str | None]:
    try:
        psc = db.session.get(PhieuSuaChua, (ma_psc or "").strip().upper())
        if not psc:
            return False, "Không tìm thấy phiếu sửa chữa.", None

        hd_cu = HoaDon.query.filter_by(maPsc=psc.maPsc).first()
        if hd_cu:
            return False, f"Phiếu {psc.maPsc} đã được lập hóa đơn ({hd_cu.maHD}).", hd_cu.maHD

        if psc.trangThai != TT_CHO_THANH_TOAN:
            return (
                False,
                f"Phiếu {psc.maPsc} đang ở trạng thái '{psc.trangThai}'. "
                f"Chỉ được thanh toán khi đã chuyển sang '{TT_CHO_THANH_TOAN}'.",
                None,
            )

        ptn = db.session.get(PhieuTiepNhan, psc.maPTN)
        if ptn and ptn.trangThai in TRANG_THAI_PTN_DA_DONG + ("Đã hủy",):
            return (
                False,
                f"Phiếu tiếp nhận {ptn.maPTN} đang ở trạng thái '{ptn.trangThai}', không thể lập hóa đơn.",
                None,
            )

        ct = _tinh_chi_tiet_psc(psc)
        tong_truoc_thue: Decimal = ct["_tong_truoc_thue_dec"]
        if tong_truoc_thue <= 0:
            return False, "Phiếu sửa chữa có tổng tiền bằng 0, không thể lập hóa đơn.", None

        ty_le_vat = to_decimal(ty_le_vat_raw)
        if ty_le_vat < 0 or ty_le_vat > 100:
            return False, "Tỷ lệ VAT phải nằm trong khoảng 0% - 100%.", None

        tien_vat = (tong_truoc_thue * ty_le_vat / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        tong_thanh_toan = tong_truoc_thue + tien_vat

        phuong_thuc_sach = (phuong_thuc or "Tiền mặt").strip()
        if phuong_thuc_sach == "Tiền mặt":
            tien_khach_dua = to_decimal(tien_khach_dua_raw)
            if tien_khach_dua < tong_thanh_toan:
                return (
                    False,
                    f"Tiền khách đưa ({tien_khach_dua:,.0f} đ) nhỏ hơn tổng thanh toán ({tong_thanh_toan:,.0f} đ).",
                    None,
                )
            tien_thua = tien_khach_dua - tong_thanh_toan
        else:
            tien_khach_dua = tong_thanh_toan
            tien_thua = Decimal("0")

        ma_tn_dung = ma_thu_ngan
        if not ma_tn_dung:
            role_tn = getattr(RoleEnum, "ThuNgan", None)
            if role_tn is not None:
                ma_tn_dung = get_ma_nv_mac_dinh(role_tn)
            else:
                nv_tn = db.session.get(NhanVien, "NV_TN01") or NhanVien.query.first()
                ma_tn_dung = nv_tn.maNV if nv_tn else "NV_TN01"

        hd = HoaDon(
            maHD=generate_ma_hd(),
            maPsc=psc.maPsc,
            maThuNgan=ma_tn_dung,
            ngayLap=datetime.now(),
            tongTienTruocThue=tong_truoc_thue,
            tyLeVAT=ty_le_vat,
            tienVAT=tien_vat,
            tongTienThanhToan=tong_thanh_toan,
            phuongThucThanhToan=phuong_thuc_sach,
            tienKhachDua=tien_khach_dua,
            tienThua=tien_thua,
            trangThai="Đã thanh toán",
        )
        db.session.add(hd)

        # Cập nhật đồng bộ trạng thái sang Đã hoàn tất
        psc.trangThai = TT_HOAN_TAT
        if ptn:
            ptn.trangThai = TT_HOAN_TAT

        db.session.commit()
        return True, f"Thanh toán thành công! Đã lập hóa đơn {hd.maHD}.", hd.maHD
    except Exception as e:
        db.session.rollback()
        return False, f"Lỗi khi lập hóa đơn: {e}", None


def load_lich_su_hoa_don(limit: int = 15) -> list[dict]:
    rows = HoaDon.query.order_by(desc(HoaDon.ngayLap)).limit(limit).all()
    ket_qua = []
    for hd in rows:
        psc = db.session.get(PhieuSuaChua, hd.maPsc)
        ptn = db.session.get(PhieuTiepNhan, psc.maPTN) if psc else None
        info = _lay_thong_tin_xe_khach(ptn)
        ket_qua.append(
            {
                "ma_hd": hd.maHD,
                "ma_psc": hd.maPsc,
                "bien_so": info["bien_so"],
                "ten_khach": info["ten_khach"],
                "ngay_lap": hd.ngayLap.strftime("%d/%m/%Y %H:%M") if hd.ngayLap else "",
                "phuong_thuc": hd.phuongThucThanhToan,
                "tong_thanh_toan": float(hd.tongTienThanhToan or 0),
                "trang_thai": hd.trangThai,
            }
        )
    return ket_qua


# ==============================================================================
# [UC5 - THÊM MỚI] UC5.1: DANH MỤC LINH KIỆN
# ==============================================================================
LK_DANG_DUNG = "Đang sử dụng"
LK_NGUNG_DUNG = "Ngừng sử dụng"


def linh_kien_to_dict(lk: LinhKien) -> dict:
    return {
        "maLK": lk.maLK,
        "tenLK": lk.tenLK,
        "donViTinh": lk.donViTinh,
        "donGia": float(lk.donGia or 0),
        "soLuongTon": int(lk.soLuongTon or 0),
        "trangThai": lk.trangThai,
    }


def tim_linh_kien(tu_khoa: str = "", trang_thai: str = "") -> list[dict]:
    query = LinhKien.query
    kw = (tu_khoa or "").strip()
    if kw:
        query = query.filter(
            LinhKien.maLK.contains(kw, autoescape=True)
            | LinhKien.tenLK.contains(kw, autoescape=True)
        )
    if trang_thai in (LK_DANG_DUNG, LK_NGUNG_DUNG):
        query = query.filter(LinhKien.trangThai == trang_thai)
    return [linh_kien_to_dict(lk) for lk in query.order_by(LinhKien.maLK).all()]


def get_nhom_linh_kien() -> list[dict]:
    """Nhóm hạng mục (theo tiền tố mã) để trang Sửa chữa xếp đúng linh kiện mới."""
    ten_loi = {l.maLoi: l.tenLoi for l in load_danh_muc_loi()}
    return [
        {"tien_to": tien_to, "ten": ten_loi[ma_loi]}
        for tien_to, ma_loi in PREFIX_TO_MA_LOI.items()
        if ma_loi in ten_loi
    ]


def _generate_ma_lk(tien_to: str) -> str:
    if tien_to not in PREFIX_TO_MA_LOI:
        tien_to = "LK"
    so_lon_nhat = 0
    for (ma,) in db.session.query(LinhKien.maLK).all():
        duoi = ma[len(tien_to):]
        if ma.startswith(tien_to) and duoi.isdecimal():
            so_lon_nhat = max(so_lon_nhat, int(duoi))
    return f"{tien_to}{so_lon_nhat + 1:03d}"


def validate_linh_kien(data: dict, ma_lk: str = None) -> tuple[dict, dict]:
    """Trả về (dữ liệu đã chuẩn hóa, lỗi theo từng trường)."""
    sach, loi = {}, {}

    for field, nhan, toi_da in (
        ("tenLK", "Tên linh kiện", 150),
        ("donViTinh", "Đơn vị tính", 30),
    ):
        value = " ".join(str(data.get(field) or "").split())
        if not value:
            loi[field] = f"{nhan} không được để trống."
        elif len(value) > toi_da:
            loi[field] = f"{nhan} tối đa {toi_da} ký tự."
        sach[field] = value

    try:
        don_gia = Decimal(str(data.get("donGia", "")).strip())
        if not don_gia.is_finite() or not 0 < don_gia <= Decimal("9999999999999"):
            raise InvalidOperation
        sach["donGia"] = don_gia.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if sach["donGia"] <= 0:
            raise InvalidOperation
    except InvalidOperation:
        loi["donGia"] = "Đơn giá phải là số lớn hơn 0 (tối đa 13 chữ số)."

    so_luong = str(data.get("soLuongTon", "")).strip()
    if re.fullmatch(r"[0-9]{1,9}", so_luong):
        sach["soLuongTon"] = int(so_luong)
    else:
        loi["soLuongTon"] = "Số lượng tồn phải là số nguyên từ 0 đến 999.999.999."

    if "tenLK" not in loi:
        query = LinhKien.query.filter(func.lower(LinhKien.tenLK) == sach["tenLK"].lower())
        if ma_lk:
            query = query.filter(LinhKien.maLK != ma_lk)
        if query.first():
            loi["tenLK"] = "Tên linh kiện đã tồn tại."

    return sach, loi


def them_linh_kien(sach: dict, tien_to: str = "") -> LinhKien:
    lk = LinhKien(maLK=_generate_ma_lk(tien_to), trangThai=LK_DANG_DUNG, **sach)
    db.session.add(lk)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise
    return lk


def sua_linh_kien(lk: LinhKien, sach: dict) -> LinhKien:
    for field, value in sach.items():
        setattr(lk, field, value)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise
    return lk


def ngung_su_dung_linh_kien(lk: LinhKien) -> LinhKien:
    lk.trangThai = LK_NGUNG_DUNG
    db.session.commit()
    return lk


def get_linh_kien(ma_lk: str, khoa_dong: bool = False) -> LinhKien | None:
    return db.session.get(LinhKien, ma_lk, with_for_update=True if khoa_dong else None)


# ==============================================================================
# [UC5 - THÊM MỚI] UC5.2 & UC5.3: QUY ĐỊNH
# ==============================================================================
QUY_DINH = {
    "vat": {"maQd": "QD_VAT", "tenQd": "Thuế VAT", "donVi": "%", "mac_dinh": "10"},
    "max_xe": {
        "maQd": "QD_MAX_XE",
        "tenQd": "Số xe tiếp nhận tối đa trong ngày",
        "donVi": "xe/ngày",
        "mac_dinh": "30",
    },
}


def _tim_quy_dinh(loai: str) -> QuyDinh | None:
    qd = db.session.get(QuyDinh, QUY_DINH[loai]["maQd"])
    if not qd and loai == "vat":
        # CSDL có sẵn có thể đặt mã khác cho quy định VAT
        qd = (
            QuyDinh.query.filter(
                QuyDinh.tenQd.contains("VAT"), QuyDinh.trangThai == "Đang áp dụng"
            )
            .order_by(desc(QuyDinh.ngayApDung))
            .first()
        )
    return qd


def get_quy_dinh(loai: str) -> dict:
    cau_hinh = QUY_DINH[loai]
    qd = _tim_quy_dinh(loai)
    if qd and qd.trangThai != "Đang áp dụng":
        qd = None
    return {
        "giaTri": str(qd.giaTri).strip() if qd else cau_hinh["mac_dinh"],
        "donVi": (qd.donVi if qd else None) or cau_hinh["donVi"],
        "ngayApDung": qd.ngayApDung.strftime("%d/%m/%Y") if qd else None,
        "nguoiCapNhat": qd.quan_ly.hoTen if qd and qd.quan_ly else None,
    }


def get_ty_le_vat() -> Decimal:
    mac_dinh = Decimal(QUY_DINH["vat"]["mac_dinh"])
    try:
        vat = Decimal(get_quy_dinh("vat")["giaTri"].rstrip("% "))
    except InvalidOperation:
        return mac_dinh
    return vat if vat.is_finite() and 0 <= vat <= 100 else mac_dinh


def dem_xe_hom_nay() -> int:
    return dem_xe_theo_ngay(date.today().strftime("%Y-%m-%d"))


def validate_quy_dinh(loai: str, gia_tri) -> tuple[str | None, str | None]:
    """Trả về (giá trị chuẩn hóa, thông báo lỗi)."""
    text = str(gia_tri if gia_tri is not None else "").strip()

    if loai == "vat":
        if not re.fullmatch(r"[0-9]{1,3}([.][0-9]{1,2})?", text) or Decimal(text) > 100:
            return None, "Thuế VAT phải là số từ 0 đến 100, tối đa 2 chữ số thập phân."
        chuan = f"{Decimal(text):f}"
        return (chuan.rstrip("0").rstrip(".") if "." in chuan else chuan), None

    if not re.fullmatch(r"[0-9]{1,4}", text) or int(text) <= 0:
        return None, "Số xe tối đa phải là số nguyên từ 1 đến 9999."
    da_nhan = dem_xe_hom_nay()
    if int(text) < da_nhan:
        return None, (
            f"Hôm nay đã tiếp nhận {da_nhan} xe. "
            f"Vui lòng nhập giới hạn từ {da_nhan} trở lên."
        )
    return str(int(text)), None


def cap_nhat_quy_dinh(loai: str, gia_tri: str) -> None:
    cau_hinh = QUY_DINH[loai]
    try:
        ma_ql = get_ma_nv_mac_dinh(RoleEnum.QuanLy)
        qd = _tim_quy_dinh(loai)
        if not qd:
            qd = QuyDinh(
                maQd=cau_hinh["maQd"], tenQd=cau_hinh["tenQd"], donVi=cau_hinh["donVi"]
            )
            db.session.add(qd)
        qd.giaTri = gia_tri
        qd.ngayApDung = date.today()
        qd.trangThai = "Đang áp dụng"
        qd.maQuanLy = ma_ql
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


# ==============================================================================
# [ĐĂNG KÝ - THÊM MỚI] TÀI KHOẢN NHÂN VIÊN
# ==============================================================================
MAT_KHAU_TOI_THIEU = 5


def ma_hoa_mat_khau(mat_khau: str) -> str:
    # phải giống cách băm trong auth_user
    return hashlib.md5(mat_khau.strip().encode("utf-8")).hexdigest()


def ds_nhan_vien() -> list[NhanVien]:
    return NhanVien.query.order_by(NhanVien.maNV).all()


def validate_nhan_vien(data) -> tuple[dict, dict]:
    sach = {
        k: str(data.get(k) or "").strip()
        for k in ("hoTen", "tenDangNhap", "soDT", "email", "chuyenMon", "vaiTro")
    }
    mat_khau = str(data.get("matKhau") or "").strip()
    loi = {}

    if not 0 < len(sach["hoTen"]) <= 100:
        loi["hoTen"] = "Họ tên không được để trống, tối đa 100 ký tự."
    if not re.fullmatch(r"[A-Za-z0-9_.]{3,50}", sach["tenDangNhap"]):
        loi["tenDangNhap"] = "Tên đăng nhập 3-50 ký tự: chữ không dấu, số, dấu _ hoặc ."
    elif NhanVien.query.filter(NhanVien.tenDangNhap == sach["tenDangNhap"]).first():
        loi["tenDangNhap"] = "Tên đăng nhập đã tồn tại."
    if len(mat_khau) < MAT_KHAU_TOI_THIEU:
        loi["matKhau"] = f"Mật khẩu cần ít nhất {MAT_KHAU_TOI_THIEU} ký tự."
    elif mat_khau != str(data.get("xacNhan") or "").strip():
        loi["xacNhan"] = "Mật khẩu nhập lại không khớp."
    if not re.fullmatch(r"0[0-9]{8,10}", sach["soDT"]):
        loi["soDT"] = "Số điện thoại gồm 9-11 chữ số, bắt đầu bằng 0."
    if sach["email"]:
        if len(sach["email"]) > 100 or not re.fullmatch(r"[^@ ]+@[^@ ]+[.][^@ ]+", sach["email"]):
            loi["email"] = "Email không hợp lệ."
        elif NhanVien.query.filter(NhanVien.email == sach["email"]).first():
            loi["email"] = "Email đã được dùng."
    if sach["vaiTro"] not in RoleEnum.__members__:
        loi["vaiTro"] = "Vui lòng chọn vai trò."
    if len(sach["chuyenMon"]) > 100:
        loi["chuyenMon"] = "Chuyên môn tối đa 100 ký tự."

    sach["matKhau"] = mat_khau
    return sach, loi


def them_nhan_vien(sach: dict) -> NhanVien:
    so = [
        int(m.group(1))
        for (ma,) in db.session.query(NhanVien.maNV).all()
        if (m := re.fullmatch(r"NV([0-9]+)", ma))
    ]
    nv = NhanVien(
        maNV=f"NV{max(so, default=0) + 1:03d}",
        hoTen=sach["hoTen"],
        tenDangNhap=sach["tenDangNhap"],
        matKhau=ma_hoa_mat_khau(sach["matKhau"]),
        soDT=sach["soDT"],
        email=sach["email"] or None,
        chuyenMon=sach["chuyenMon"] or None,
        vaiTro=RoleEnum[sach["vaiTro"]],
        trangThai="Đang làm việc",
    )
    db.session.add(nv)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise
    return nv
