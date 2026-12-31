from sqlalchemy.exc import IntegrityError
from sqlalchemy import desc
from SuaXeApp import db
from SuaXeApp.models import PhieuTiepNhan, LinhKien, PhieuSuaChua, ChiTietPhieuSua, ChiTietLinhKien, generate_ma_ptn


def load_xe(tu_khoa=None):
    """Lấy danh sách phiếu tiếp nhận xe; nếu có nhập biển số thì lọc gần đúng."""
    query = PhieuTiepNhan.query.order_by(PhieuTiepNhan.id.desc())

    if tu_khoa:
        kw = tu_khoa.strip().upper()
        query = query.filter(
            (PhieuTiepNhan.ma_ptn.ilike(f"%{kw}%"))
            | (PhieuTiepNhan.bien_so.ilike(f"%{kw}%"))
        )

    return query.all()


def get_xe_by_tu_khoa(tu_khoa):
    if not tu_khoa:
        return None
    kw = tu_khoa.strip().upper()

    by_ma = (
        PhieuTiepNhan.query.filter(PhieuTiepNhan.ma_ptn == kw)
        .order_by(PhieuTiepNhan.id.desc())
        .first()
    )
    if by_ma:
        return by_ma

    return (
        PhieuTiepNhan.query.filter(PhieuTiepNhan.bien_so == kw)
        .order_by(PhieuTiepNhan.id.desc())
        .first()
    )

def get_xe_by_bien_so(bien_so):
    return get_xe_by_tu_khoa(bien_so)


def get_ds_goi_y_tra_cuu(session, include_ma=True):
    cols = (
        (PhieuTiepNhan.ma_ptn, PhieuTiepNhan.bien_so)
        if include_ma
        else (PhieuTiepNhan.bien_so,)
    )
    rows = (
        session.query(*cols, PhieuTiepNhan.id)
        .order_by(desc(PhieuTiepNhan.id))
        .all()
    )

    seen = set()
    result = []
    for row in rows:
        for val in row[:-1]:
            text = (val or "").strip()
            key = text.upper()
            if key and key not in seen:
                seen.add(key)
                result.append(text)
    return result

def them_phieu_tiep_nhan(ten_khach, bien_so, loai_xe, ngay_nhan, mo_ta_loi):
    """Tạo bản ghi mới trong bảng phieu_tiep_nhan và lưu xuống MySQL."""
    ngay_clean = ngay_nhan.strip()
    bs_clean = bien_so.strip().upper()
    for _ in range(3):
        ma_ptn = generate_ma_ptn(ngay_clean)
        phieu = PhieuTiepNhan(
            ma_ptn=ma_ptn,
            ten_khach=ten_khach.strip(),
            bien_so=bs_clean,
            loai_xe=loai_xe.strip(),
            ngay_nhan=ngay_clean,
            mo_ta_loi=mo_ta_loi.strip(),
            trang_thai="Đang sửa chữa",
        )
        db.session.add(phieu)
        try:
            db.session.commit()
            return phieu
        except IntegrityError:
            db.session.rollback()

    raise RuntimeError("Không thể sinh mã phiếu tiếp nhận duy nhất, vui lòng thử lại.")


def cap_nhat_trang_thai_xe(bien_so, trang_thai_moi):
    """Cập nhật trạng thái của xe khớp biển số và lưu lại vào MySQL."""
    xe = get_xe_by_bien_so(bien_so)
    if not xe:
        return None

    xe.trang_thai = trang_thai_moi.strip()
    db.session.commit()
    return xe

def dem_xe_theo_ngay(ngay_nhan: str) -> int:
    return PhieuTiepNhan.query.filter_by(ngay_nhan=ngay_nhan).count()

def load_nhan_xe_theo_ngay(ngay_nhan: str = None, tu_khoa: str = "", tat_ca: bool = False):
    query = PhieuTiepNhan.query

    if tu_khoa:
        kw = tu_khoa.strip().upper()
        query = query.filter(
            (PhieuTiepNhan.ma_ptn.ilike(f"%{kw}%"))
            | (PhieuTiepNhan.bien_so.ilike(f"%{kw}%"))
        )
    elif not tat_ca and ngay_nhan:
        query = query.filter(PhieuTiepNhan.ngay_nhan == ngay_nhan)

    return query.order_by(PhieuTiepNhan.id.desc()).all()

#khi đối chiếu xe -> thực hiện cập nhật theo id
def cap_nhat_trang_thai_by_id(phieu_id: int, trang_thai_moi: str):
    phieu = PhieuTiepNhan.query.get(phieu_id)
    if phieu:
        phieu.trang_thai = trang_thai_moi
        db.session.commit()

def load_linh_kien(session):
    return session.query(LinhKien).all()

def get_phieu_tiep_nhan_by_tu_khoa(session, tu_khoa: str):
    if not tu_khoa:
        return None
    kw = tu_khoa.strip().upper()

    by_ma = (
        session.query(PhieuTiepNhan)
        .filter(PhieuTiepNhan.ma_ptn == kw)
        .order_by(PhieuTiepNhan.id.desc())
        .first()
    )
    if by_ma:
        return by_ma

    return (
        session.query(PhieuTiepNhan)
        .filter(PhieuTiepNhan.bien_so.ilike(f"%{kw}%"))
        .order_by(PhieuTiepNhan.id.desc())
        .first()
    )

def get_phieu_tiep_nhan_by_bien_so(session, bien_so: str):
    return get_phieu_tiep_nhan_by_tu_khoa(session, bien_so)

def load_phieu_sua_chua_by_tu_khoa(session, tu_khoa: str):
    if not tu_khoa:
        return []
    kw = tu_khoa.strip().upper()

    by_ma = (
        session.query(PhieuSuaChua)
        .join(PhieuTiepNhan, PhieuSuaChua.phieu_tiep_nhan_id == PhieuTiepNhan.id)
        .filter(PhieuTiepNhan.ma_ptn == kw)
        .order_by(PhieuSuaChua.id.desc())
        .all()
    )
    if by_ma:
        return by_ma

    return (
        session.query(PhieuSuaChua)
        .filter(PhieuSuaChua.bien_so.ilike(f"%{kw}%"))
        .order_by(PhieuSuaChua.id.desc())
        .all()
    )

def load_phieu_sua_chua_by_bien_so(session, bien_so: str):
    return load_phieu_sua_chua_by_tu_khoa(session, bien_so)

def luu_phieu_sua_chua(session, phieu_tiep_nhan_id: int,
                       bien_so: str, ngay_lap: str, ds_chi_tiet: list, ghi_chu: str =""):
    tong_tien = 0.0
    items_to_save = []

    try:
        for item in ds_chi_tiet:
            lk = session.query(LinhKien).get(int(item["linh_kien_id"]))
            so_luong = int(item["so_luong"])
            ton_kho = getattr(lk, "so_luong_ton_kho", None)
            if ton_kho is None:
                ton_kho = getattr(lk, "ton_kho", 0)

            if not lk or ton_kho <= 0 or so_luong > ton_kho:
                ten = lk.ten_linh_kien if lk else "Linh kiện"
                return False, f"Linh kiện đã hết hoặc không đủ tồn kho ({ten}). Vui lòng chọn linh kiện khác."

            raw_tc = item.get("tien_cong", 0)
            try:
                tien_cong = max(0.0, float(raw_tc)) if str(raw_tc).strip() != "" else 0.0
            except (TypeError, ValueError):
                tien_cong = 0.0

            thanh_tien = lk.don_gia * so_luong
            tong_tien += thanh_tien
            items_to_save.append((lk, so_luong, thanh_tien, tien_cong))

        ghi_chu_clean = (ghi_chu or "").strip() or None
        psc = PhieuSuaChua(
            phieu_tiep_nhan_id=phieu_tiep_nhan_id,
            bien_so=bien_so,
            ngay_lap=ngay_lap,
            tong_tien=tong_tien,
            ghi_chu=ghi_chu_clean,
        )
        session.add(psc)
        session.flush()

        for lk, so_luong, thanh_tien, tien_cong in items_to_save:
            ct = ChiTietPhieuSua(
                phieu_sua_chua_id=psc.id,
                linh_kien_id=lk.id,
                hang_muc=lk.hang_muc,
                ten_linh_kien=lk.ten_linh_kien,
                don_gia=lk.don_gia,
                so_luong=so_luong,
                thanh_tien=thanh_tien,
                tien_cong=tien_cong,
            )
            ct_lk = ChiTietLinhKien(
                phieu_sua_chua_id=psc.id,
                linh_kien_id=lk.id,
                so_luong=so_luong,
                don_gia_tai_luc_lap_phieu=lk.don_gia,
                thanh_tien=thanh_tien,
            )
            lk.so_luong_ton_kho -= so_luong
            session.add_all([ct, ct_lk])

        phieu_tn = session.query(PhieuTiepNhan).get(phieu_tiep_nhan_id)
        if phieu_tn:
            phieu_tn.trang_thai = "Đang sửa chữa"

        session.commit()
        return True, "Lập phiếu sửa chữa thành công"
    except Exception as e:
        session.rollback()
        return False, f"Lỗi khi lưu phiếu sửa chữa: {e}"

def cap_nhat_trang_thai_2_phieu(trang_thai_moi, phieu_tiep_nhan_id=None, bien_so=None, phieu_sua_chua_id=None):
    tt = trang_thai_moi.strip()
    tn_id = str(phieu_tiep_nhan_id).strip() if phieu_tiep_nhan_id is not None else ""
    psc_id = str(phieu_sua_chua_id).strip() if phieu_sua_chua_id is not None else ""

    if tn_id.isdigit():
        cap_nhat_trang_thai_by_id(int(tn_id), tt)
    elif bien_so:
        cap_nhat_trang_thai_xe(bien_so, tt)

    psc = PhieuSuaChua.query.get(int(psc_id)) if psc_id.isdigit() else None
    if psc:
        psc.trang_thai = tt
    elif bien_so:
        PhieuSuaChua.query.filter_by(bien_so=bien_so.strip().upper()).update(
            {"trang_thai": tt}, synchronize_session=False
        )

    db.session.commit()