"""Công cụ tài khoản, chạy ở thư mục gốc dự án:
    python dat_mat_khau.py                         xem tài khoản và lý do không đăng nhập được
    python dat_mat_khau.py <tenDangNhap>           đặt lại mật khẩu
    python dat_mat_khau.py --tao-quan-ly <ten>     tạo tài khoản Quản lý đầu tiên
"""
import getpass
import re
import sys

from SuaXeApp import app, dao, db
from SuaXeApp.models import NhanVien

DANG_LAM = "Đang làm việc"


def hoi_mat_khau() -> str:
    mat_khau = getpass.getpass("Mật khẩu mới (gõ sẽ không hiện): ").strip()
    if len(mat_khau) < dao.MAT_KHAU_TOI_THIEU:
        sys.exit(f"Mật khẩu cần ít nhất {dao.MAT_KHAU_TOI_THIEU} ký tự.")
    return mat_khau


def liet_ke():
    ds = dao.ds_nhan_vien()
    if not ds:
        print("Bảng NhanVien đang trống. Dùng: python dat_mat_khau.py --tao-quan-ly admin")
    for nv in ds:
        van_de = []
        if not re.fullmatch(r"[0-9a-f]{32}", nv.matKhau):
            van_de.append("mật khẩu chưa ở dạng MD5")
        if nv.trangThai != DANG_LAM:
            van_de.append(f"trạng thái là '{nv.trangThai}'")
        print(f"{nv.maNV} | {nv.tenDangNhap} | {nv.vaiTro.value} | {', '.join(van_de) or 'ổn'}")


with app.app_context():
    args = sys.argv[1:]
    if not args:
        liet_ke()
    elif args[0] == "--tao-quan-ly" and len(args) == 2:
        mat_khau = hoi_mat_khau()
        sach, loi = dao.validate_nhan_vien({
            "hoTen": "Quản lý", "tenDangNhap": args[1], "soDT": "0900000000",
            "vaiTro": "QuanLy", "matKhau": mat_khau, "xacNhan": mat_khau,
        })
        if loi:
            sys.exit(" ".join(loi.values()))
        print("Đã tạo", dao.them_nhan_vien(sach).maNV)
    else:
        nv = NhanVien.query.filter_by(tenDangNhap=args[0]).first()
        if not nv:
            sys.exit("Không tìm thấy tài khoản.")
        nv.matKhau = dao.ma_hoa_mat_khau(hoi_mat_khau())
        if nv.trangThai != DANG_LAM:
            if input(f"Trạng thái '{nv.trangThai}'. Đổi thành '{DANG_LAM}'? (c/k) ").lower() == "c":
                nv.trangThai = DANG_LAM
        db.session.commit()
        print("Đã đặt mật khẩu cho", nv.tenDangNhap)
