"""Xem tài khoản:  python dat_mat_khau.py
Đặt mật khẩu:   python dat_mat_khau.py <tenDangNhap>"""
import getpass
import hashlib
import sys

from SuaXeApp import app, db
from SuaXeApp.models import NhanVien

with app.app_context():
    if len(sys.argv) < 2:
        for nv in NhanVien.query.order_by(NhanVien.maNV):
            print(f"{nv.maNV:10} {nv.tenDangNhap:20} {nv.vaiTro.value:12} {nv.trangThai}")
        sys.exit()

    nv = NhanVien.query.filter_by(tenDangNhap=sys.argv[1]).first()
    if not nv:
        sys.exit("Không tìm thấy tài khoản.")
    mat_khau = getpass.getpass("Mật khẩu mới: ").strip()
    if len(mat_khau) < 6:
        sys.exit("Mật khẩu cần ít nhất 6 ký tự.")
    # cùng cách băm với dao.auth_user
    nv.matKhau = hashlib.md5(mat_khau.encode("utf-8")).hexdigest()
    db.session.commit()
    print(f"Đã đặt mật khẩu cho {nv.tenDangNhap}.")
