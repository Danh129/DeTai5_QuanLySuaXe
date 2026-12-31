from datetime import datetime
from enum import Enum as UserEnum
from flask_login import UserMixin
from SuaXeApp import db


class RoleEnum(UserEnum):
    LeTan = "LeTan"
    KyThuatVien = "KyThuatVien"
    ThuNgan = "ThuNgan"
    QuanLy = "QuanLy"


class NhanVien(db.Model, UserMixin):
    __tablename__ = "NhanVien"

    maNV = db.Column(db.String(20), primary_key=True)
    hoTen = db.Column(db.String(100), nullable=False)
    tenDangNhap = db.Column(db.String(50), nullable=False, unique=True)
    matKhau = db.Column(db.String(255), nullable=False)
    soDT = db.Column(db.String(15), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=True)
    trangThai = db.Column(db.String(30), nullable=False, default="Đang làm việc")
    vaiTro = db.Column(db.Enum(RoleEnum), nullable=False)
    chuyenMon = db.Column(db.String(100), nullable=True)
    def get_id(self):
        return self.maNV

    def __str__(self):
        return f"{self.hoTen} ({self.maNV})"

class KhachHang(db.Model):
    __tablename__ = "KhachHang"

    maKH = db.Column(db.String(20), primary_key=True)
    hoTen = db.Column(db.String(100), nullable=False)
    soDT = db.Column(db.String(15), nullable=True)
    diaChi = db.Column(db.String(255), nullable=True)
    email = db.Column(db.String(100), nullable=True)
    ghiChu = db.Column(db.Text, nullable=True)

    ds_xe = db.relationship("Xe", back_populates="khach_hang", lazy=True)



class LoaiXe(db.Model):
    __tablename__ = "LoaiXe"

    maLoaiXe = db.Column(db.String(20), primary_key=True)
    tenLoaiXe = db.Column(db.String(100), nullable=False, unique=True)
    moTa = db.Column(db.Text, nullable=True)

    ds_xe = db.relationship("Xe", back_populates="loai_xe", lazy=True)


class Xe(db.Model):
    __tablename__ = "Xe"

    bienSoXe = db.Column(db.String(20), primary_key=True)
    hangXe = db.Column(db.String(50), nullable=True)
    mauXe = db.Column(db.String(30), nullable=True)
    namSanXuat = db.Column(db.Integer, nullable=True)
    soKhung = db.Column(db.String(50), unique=True, nullable=True)
    soMay = db.Column(db.String(50), unique=True, nullable=True)
    maKH = db.Column(
        db.String(20),
        db.ForeignKey("KhachHang.maKH", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
    )
    maLoaiXe = db.Column(
        db.String(20),
        db.ForeignKey("LoaiXe.maLoaiXe", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
    )

    khach_hang = db.relationship("KhachHang", back_populates="ds_xe")
    loai_xe = db.relationship("LoaiXe", back_populates="ds_xe")
    ds_phieu_tiep_nhan = db.relationship(
        "PhieuTiepNhan", back_populates="xe", lazy=True
    )



class PhieuTiepNhan(db.Model):
    __tablename__ = "PhieuTiepNhan"

    maPTN = db.Column(db.String(20), primary_key=True)
    ngayTiepNhan = db.Column(db.DateTime, nullable=False, default=datetime.now)
    moTaTinhTrang = db.Column(db.Text, nullable=False)
    bienSoXe = db.Column(
        db.String(20),
        db.ForeignKey("Xe.bienSoXe", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
    )
    maLeTan = db.Column(
        db.String(20),
        db.ForeignKey("NhanVien.maNV", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
    )
    trangThai = db.Column(db.String(50), nullable=False, default="Chờ sửa chữa")

    xe = db.relationship("Xe", back_populates="ds_phieu_tiep_nhan")
    le_tan = db.relationship("NhanVien", foreign_keys=[maLeTan])
    phieu_sua_chua = db.relationship(
        "PhieuSuaChua", back_populates="phieu_tiep_nhan", uselist=False
    )



class PhieuSuaChua(db.Model):
    __tablename__ = "PhieuSuaChua"

    maPsc = db.Column(db.String(20), primary_key=True)
    maPTN = db.Column(
        db.String(20),
        db.ForeignKey("PhieuTiepNhan.maPTN", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )
    maKTV = db.Column(
        db.String(20),
        db.ForeignKey("NhanVien.maNV", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
    )
    ngaySuaChua = db.Column(db.DateTime, nullable=False, default=datetime.now)
    trangThai = db.Column(db.String(60), nullable=False, default="Đang sửa chữa")
    ghiChu = db.Column(db.Text, nullable=True)

    phieu_tiep_nhan = db.relationship("PhieuTiepNhan", back_populates="phieu_sua_chua")
    ky_thuat_vien = db.relationship("NhanVien", foreign_keys=[maKTV])
    ds_chi_tiet_sua_chua = db.relationship(
        "ChiTietSuaChua",
        back_populates="phieu_sua_chua",
        cascade="all, delete-orphan",
    )
    ds_chi_tiet_linh_kien = db.relationship(
        "ChiTietLinhKien",
        back_populates="phieu_sua_chua",
        cascade="all, delete-orphan",
    )
    hoa_don = db.relationship(
        "HoaDon", back_populates="phieu_sua_chua", uselist=False
    )



class DanhMucLoi(db.Model):
    __tablename__ = "DanhMucLoi"

    maLoi = db.Column(db.String(20), primary_key=True)
    tenLoi = db.Column(db.String(150), nullable=False)
    tienCong = db.Column(db.Numeric(15, 2), nullable=False, default=0)
    moTa = db.Column(db.Text, nullable=True)
    trangThai = db.Column(db.String(30), nullable=False, default="Đang áp dụng")



class ChiTietSuaChua(db.Model):
    __tablename__ = "ChiTietSuaChua"

    maChiTietSC = db.Column(db.String(20), primary_key=True)
    maPsc = db.Column(
        db.String(20),
        db.ForeignKey("PhieuSuaChua.maPsc", onupdate="CASCADE", ondelete="CASCADE"),
        nullable=False,
    )
    maLoi = db.Column(
        db.String(20),
        db.ForeignKey("DanhMucLoi.maLoi", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
    )
    noiDungSuaChua = db.Column(db.Text, nullable=False)
    tienCongThucTe = db.Column(db.Numeric(15, 2), nullable=False, default=0)
    ghiChu = db.Column(db.Text, nullable=True)

    phieu_sua_chua = db.relationship(
        "PhieuSuaChua", back_populates="ds_chi_tiet_sua_chua"
    )
    danh_muc_loi = db.relationship("DanhMucLoi")



class LinhKien(db.Model):
    __tablename__ = "LinhKien"

    maLK = db.Column(db.String(20), primary_key=True)
    tenLK = db.Column(db.String(150), nullable=False, unique=True)
    donViTinh = db.Column(db.String(30), nullable=False)
    donGia = db.Column(db.Numeric(15, 2), nullable=False)
    soLuongTon = db.Column(db.Integer, nullable=False, default=0)
    trangThai = db.Column(db.String(30), nullable=False, default="Đang sử dụng")



class ChiTietLinhKien(db.Model):
    __tablename__ = "ChiTietLinhKien"

    maPsc = db.Column(
        db.String(20),
        db.ForeignKey("PhieuSuaChua.maPsc", onupdate="CASCADE", ondelete="CASCADE"),
        primary_key=True,
    )
    maLK = db.Column(
        db.String(20),
        db.ForeignKey("LinhKien.maLK", onupdate="CASCADE", ondelete="RESTRICT"),
        primary_key=True,
    )
    soLuong = db.Column(db.Integer, nullable=False)
    donGiaTaiThoiDiem = db.Column(db.Numeric(15, 2), nullable=False)
    thanhTien = db.Column(db.Numeric(15, 2), nullable=False, default=0)

    phieu_sua_chua = db.relationship(
        "PhieuSuaChua", back_populates="ds_chi_tiet_linh_kien"
    )
    linh_kien = db.relationship("LinhKien")

class HoaDon(db.Model):
    __tablename__ = "HoaDon"

    maHD = db.Column(db.String(20), primary_key=True)
    maPsc = db.Column(
        db.String(20),
        db.ForeignKey("PhieuSuaChua.maPsc", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )
    maThuNgan = db.Column(
        db.String(20),
        db.ForeignKey("NhanVien.maNV", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
    )
    ngayLap = db.Column(db.DateTime, nullable=False, default=datetime.now)
    tongTienTruocThue = db.Column(db.Numeric(15, 2), nullable=False)
    tyLeVAT = db.Column(db.Numeric(5, 2), nullable=False, default=10.00)
    tienVAT = db.Column(db.Numeric(15, 2), nullable=False, default=0)
    tongTienThanhToan = db.Column(db.Numeric(15, 2), nullable=False)
    phuongThucThanhToan = db.Column(db.String(50), nullable=False)
    maGiaoDich = db.Column(db.String(100), nullable=True)
    tienKhachDua = db.Column(db.Numeric(15, 2), nullable=True)
    tienThua = db.Column(db.Numeric(15, 2), nullable=False, default=0)
    trangThai = db.Column(db.String(50), nullable=False, default="Đã thanh toán")

    phieu_sua_chua = db.relationship("PhieuSuaChua", back_populates="hoa_don")
    thu_ngan = db.relationship("NhanVien", foreign_keys=[maThuNgan])



class QuyDinh(db.Model):
    __tablename__ = "QuyDinh"

    maQd = db.Column(db.String(20), primary_key=True)
    tenQd = db.Column(db.String(150), nullable=False)
    giaTri = db.Column(db.String(100), nullable=False)
    donVi = db.Column(db.String(30), nullable=True)
    ngayApDung = db.Column(db.Date, nullable=False)
    trangThai = db.Column(db.String(30), nullable=False, default="Đang áp dụng")
    maQuanLy = db.Column(
        db.String(20),
        db.ForeignKey("NhanVien.maNV", onupdate="CASCADE", ondelete="SET NULL"),
        nullable=True,
    )

    quan_ly = db.relationship("NhanVien", foreign_keys=[maQuanLy])



class BaoCaoThongKe(db.Model):
    __tablename__ = "BaoCaoThongKe"

    maBaoCao = db.Column(db.String(20), primary_key=True)
    maQuanLy = db.Column(
        db.String(20),
        db.ForeignKey("NhanVien.maNV", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
    )
    loaiBaoCao = db.Column(db.String(100), nullable=False)
    tuNgay = db.Column(db.Date, nullable=False)
    denNgay = db.Column(db.Date, nullable=False)
    ngayTao = db.Column(db.DateTime, nullable=False, default=datetime.now)
    duLieuKetQua = db.Column(db.Text, nullable=True)

    quan_ly = db.relationship("NhanVien", foreign_keys=[maQuanLy])