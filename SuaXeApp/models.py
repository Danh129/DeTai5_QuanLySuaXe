import json
import os
from datetime import datetime
from sqlalchemy import Column, ForeignKey, Integer, String, Text, Float
from sqlalchemy.orm import relationship

from SuaXeApp import db, app

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

class Base(db.Model):
    __abstract__ = True
    id = Column(Integer, primary_key=True, autoincrement=True)

class Category(Base):
    __tablename__ = "category"
    name = Column(String(150), nullable=False, unique=True)
    products = relationship("Product", backref="category", lazy=True)

class Product(Base):
    __tablename__ = "product"
    hang_muc = Column(String(150), nullable=False)
    ten_linh_kien = Column(String(150), nullable=False)
    don_gia = Column(Integer, nullable=False, default=0)
    so_luong_ton_kho = Column(
        Integer, nullable=False, default=0
    )
    cate_id = Column(
        Integer, ForeignKey(Category.id), nullable=False
    )

class PhieuTiepNhan(Base):
    __tablename__ = "phieu_tiep_nhan"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_ptn = Column(String(20), unique=True, nullable=False, index=True)
    ten_khach = Column(String(150), nullable=False)
    bien_so = Column(String(30), nullable=False, index=True)
    loai_xe = Column(String(50), nullable=False)
    ngay_nhan = Column(String(20), nullable=False)
    mo_ta_loi = Column(Text, nullable=True)
    trang_thai = Column(
        String(100), nullable=False, default="Đang sửa chữa"
    )

def parse_ngay_nhan(ngay_str: str | None) -> datetime:
    if ngay_str:
        for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(ngay_str.strip(), fmt)
            except ValueError:
                continue
    return datetime.now()


def generate_ma_ptn(ngay_str: str | None = None) -> str:
    dt = parse_ngay_nhan(ngay_str)
    prefix = f"MP{dt.strftime('%d%m%y')}"
    last = (
        PhieuTiepNhan.query.filter(PhieuTiepNhan.ma_ptn.like(f"{prefix}%"))
        .order_by(PhieuTiepNhan.ma_ptn.desc())
        .first()
    )
    next_seq = 1
    if last and last.ma_ptn:
        tail = last.ma_ptn[len(prefix) :]
        if tail.isdigit():
            next_seq = int(tail) + 1
    return f"{prefix}{next_seq:03d}"


class LinhKien(Base):
    __tablename__ = "linh_kien"
    id = Column(Integer, primary_key=True, autoincrement=True)
    hang_muc = Column(String(150), nullable=False)
    ten_linh_kien = Column(String(150), nullable=False)
    don_gia = Column(Float, nullable=False, default=0)
    so_luong_ton_kho = Column(Integer, nullable=False, default=0)

class PhieuSuaChua(Base):
    __tablename__ = "phieu_sua_chua"
    id = Column(Integer, primary_key=True, autoincrement=True)
    phieu_tiep_nhan_id = Column(Integer, ForeignKey(PhieuTiepNhan.id), nullable=False)
    bien_so = Column(String(30), nullable=False, index=True)
    ngay_lap = Column(String(20), nullable=False)
    tong_tien = Column(Float, nullable=False, default=0)
    ghi_chu = Column(Text, nullable=True)
    trang_thai = Column(
        String(100), nullable=False, default="Đang sửa chữa"
    )
    chi_tiet_phieu_sua = relationship("ChiTietPhieuSua",
                                      backref="phieu_sua_chua",
                                      cascade="all, delete-orphan")

class ChiTietPhieuSua(Base):
    __tablename__ = "chi_tiet_sua_chua"

    id = Column(Integer, primary_key=True, autoincrement=True)
    phieu_sua_chua_id = Column(Integer, ForeignKey("phieu_sua_chua.id"), nullable=False)
    linh_kien_id = Column(Integer, ForeignKey("linh_kien.id"), nullable=False)
    hang_muc = Column(String(150), nullable=False)
    ten_linh_kien = Column(String(150), nullable=False)
    don_gia = Column(Float, nullable=False)
    so_luong = Column(Integer, nullable=False)
    tien_cong = Column(Float, nullable=False, default=0)
    thanh_tien = Column(Float, nullable=False)


class ChiTietLinhKien(Base):
    __tablename__ = "chi_tiet_linh_kien"

    phieu_sua_chua_id = Column(Integer, ForeignKey("phieu_sua_chua.id"), nullable=False)
    linh_kien_id = Column(Integer, ForeignKey("linh_kien.id"), nullable=False)
    so_luong = Column(Integer, nullable=False, default=1)
    don_gia_tai_luc_lap_phieu = Column(Float, nullable=False, default=0)
    thanh_tien = Column(Float, nullable=False, default=0)

    # Quan hệ (tùy chọn để dễ query ở trang Thanh toán)
    phieu_sua_chua = relationship("PhieuSuaChua", backref="chi_tiet_linh_kien")
    linh_kien = relationship("LinhKien", backref="chi_tiet_linh_kien")

def seed_data():
    cates_file = os.path.join(DATA_DIR, "cates.json")
    prods_file = os.path.join(DATA_DIR, "products.json")
    # 1. Category: có rồi thì bỏ qua/cập nhật, chưa có thì thêm
    if os.path.exists(cates_file):
        with open(cates_file, encoding="utf-8") as f:
            for c in json.load(f):
                cate_id = int(c["id"])
                cate = db.session.get(Category, cate_id)
                if cate:
                    cate.name = c["name"]
                else:
                    db.session.add(Category(id=cate_id, name=c["name"]))
        db.session.commit()

    # 2. Product & LinhKien: đồng bộ từng món theo id
    if os.path.exists(prods_file):
        with open(prods_file, encoding="utf-8") as f:
            for p in json.load(f):
                item_id = int(p["id"])
                cate_id = int(p["cate_id"])
                hang_muc = p["hang_muc"]
                ten_lk = p["ten_linh_kien"]
                don_gia = int(p.get("don_gia", 0))
                ton_kho = int(p.get("so_luong_ton_kho", 0))

                prod = db.session.get(Product, item_id)
                if prod:
                    prod.cate_id = cate_id
                    prod.hang_muc = hang_muc
                    prod.ten_linh_kien = ten_lk
                    prod.don_gia = don_gia
                    prod.so_luong_ton_kho = ton_kho
                else:
                    db.session.add(
                        Product(
                            id=item_id,
                            cate_id=cate_id,
                            hang_muc=hang_muc,
                            ten_linh_kien=ten_lk,
                            don_gia=don_gia,
                            so_luong_ton_kho=ton_kho,
                        )
                    )

                lk = db.session.get(LinhKien, item_id)
                if lk:
                    lk.hang_muc = hang_muc
                    lk.ten_linh_kien = ten_lk
                    lk.don_gia = float(don_gia)
                    lk.so_luong_ton_kho = ton_kho
                else:
                    db.session.add(
                        LinhKien(
                            id=item_id,
                            hang_muc=hang_muc,
                            ten_linh_kien=ten_lk,
                            don_gia=float(don_gia),
                            so_luong_ton_kho=ton_kho,
                        )
                    )
        db.session.commit()
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        seed_data()
        print("Đã tạo bảng và nạp dữ liệu thành công")