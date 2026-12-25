# Truy xuất CSDL (đếm xe/ngày, kiểm tra biển số, lưu phiếu, trừ kho)

from SuaXeApp import db
from SuaXeApp.models import PhieuTiepNhan, LinhKien, PhieuSuaChua, ChiTietPhieuSua


def load_xe(bien_so=None):
    """Lấy danh sách phiếu tiếp nhận xe; nếu có nhập biển số thì lọc gần đúng."""
    # order_by(PhieuTiepNhan.id.desc()) để xe mới thêm nằm lên trên
    query = PhieuTiepNhan.query.order_by(PhieuTiepNhan.id.desc())

    if bien_so:
        # Chuẩn hóa chữ hoa và bỏ khoảng trắng thừa để tra cứu đồng nhất
        bs = bien_so.strip().upper()
        query = query.filter(PhieuTiepNhan.bien_so.contains(bs))

    return query.all()


def get_xe_by_bien_so(bien_so):
    """Đối chiếu thông tin và trạng thái mới nhất của 1 xe theo biển số chính xác."""
    if not bien_so:
        return None

    bs = bien_so.strip().upper()
    return (
        PhieuTiepNhan.query.filter(PhieuTiepNhan.bien_so == bs)
        .order_by(PhieuTiepNhan.id.desc())
        .first()
    )


def them_phieu_tiep_nhan(ten_khach, bien_so, loai_xe, ngay_nhan, mo_ta_loi):
    """Tạo bản ghi mới trong bảng phieu_tiep_nhan và lưu xuống MySQL."""
    phieu = PhieuTiepNhan(
        ten_khach=ten_khach.strip(),
        bien_so=bien_so.strip().upper(),
        loai_xe=loai_xe.strip(),
        ngay_nhan=ngay_nhan.strip(),
        mo_ta_loi=mo_ta_loi.strip(),
        trang_thai="Đang sửa chữa",  # Trạng thái mặc định khi xe mới vào xưởng
    )
    db.session.add(phieu)     # Đưa object vào phiên làm việc của SQLAlchemy
    db.session.commit()       # Ghi thật xuống bảng MySQL
    return phieu


def cap_nhat_trang_thai_xe(bien_so, trang_thai_moi):
    """Cập nhật trạng thái của xe khớp biển số và lưu lại vào MySQL."""
    xe = get_xe_by_bien_so(bien_so)
    if not xe:
        return None

    xe.trang_thai = trang_thai_moi.strip()
    db.session.commit()       # Chỉ cần sửa thuộc tính trên object đang quản lý rồi commit
    return xe

def dem_xe_theo_ngay(ngay_nhan: str) -> int:
    return PhieuTiepNhan.query.filter_by(ngay_nhan=ngay_nhan).count()

def load_nhan_xe_theo_ngay(ngay_nhan: str = None, bien_so: str = "", tat_ca: bool = False):
    query = PhieuTiepNhan.query

    if bien_so:
        query = query.filter(PhieuTiepNhan.bien_so.ilike(f"%{bien_so}%"))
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

def get_phieu_tiep_nhan_by_bien_so(session, bien_so: str):
    return (
        session.query(PhieuTiepNhan)
        .filter(PhieuTiepNhan.bien_so.ilike(f"%{bien_so}%"))
        .order_by(PhieuTiepNhan.id.desc())
        .first()
    )

def load_phieu_sua_chua_by_bien_so(session, bien_so: str):
    if not bien_so:
        return []
    bs = bien_so.strip().upper()
    return (
        session.query(PhieuSuaChua)
        .filter(PhieuSuaChua.bien_so.ilike(f"%{bs}%"))
        .order_by(PhieuSuaChua.id.desc())
        .all()
    )

def luu_phieu_sua_chua(session, phieu_tiep_nhan_id: int,
                       bien_so: str, ngay_lap: str, ds_chi_tiet: list, ghi_chu: str =""):
    tong_tien = 0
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

            thanh_tien = lk.don_gia * so_luong
            tong_tien += thanh_tien

            raw_tc = item.get("tien_cong", 0)
            try:
                tien_cong = max(0.0, float(raw_tc)) if str(raw_tc).strip() != "" else 0.0
            except (TypeError, ValueError):
                tien_cong = 0.0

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
            lk.so_luong_ton_kho -= so_luong
            session.add(ct)

        phieu_tn = session.query(PhieuTiepNhan).get(phieu_tiep_nhan_id)
        if phieu_tn:
            phieu_tn.trang_thai = "Đang sửa chữa"

        session.commit()
        return True, "Lập phiếu sửa chữa thành công"
    except Exception as e:
        session.rollback()
        return False, f"Lỗi khi lưu phiếu sửa chữa: {e}"

# Cap nhat trang thái 2 phiếu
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