from datetime import datetime
from flask import render_template, request, redirect, url_for
from SuaXeApp import utils


from SuaXeApp import app, db, dao
from SuaXeApp.models import PhieuTiepNhan, seed_data

app.jinja_env.filters["vnd"] = utils.format_vnd

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/tiep-nhan", methods=["GET", "POST"])
def tiepnhan():
    msg = None
    error = None

    # 1. Lưu xe mới nếu người dùng gửi form
    if request.method == "POST":
        ten_khach = request.form.get("ten_khach", "").strip()
        bien_so = request.form.get("bien_so", "").strip().upper()
        loai_xe = request.form.get("loai_xe", "Xe máy").strip()
        ngay_nhan = request.form.get("ngay_nhan", "").strip() or datetime.now().strftime("%d/%m/%Y")
        mo_ta_loi = request.form.get("mo_ta_loi", "").strip()

        if not ten_khach or not bien_so:
            error = "Vui lòng nhập đầy đủ Tên khách hàng và Biển số xe."
        else:
            dao.them_phieu_tiep_nhan(ten_khach, bien_so, loai_xe, ngay_nhan, mo_ta_loi)
            return redirect(url_for("tiepnhan", msg=f"Đã lưu phiếu xe {bien_so}"))

    # 2. Lấy biển số từ ô tìm kiếm để đối chiếu thông tin & trạng thái
    msg = request.args.get("msg")
    bien_so_tra_cuu = request.args.get("bien_so", "").strip().upper()
    xe_doi_chieu = dao.get_xe_by_bien_so(bien_so_tra_cuu) \
    if bien_so_tra_cuu else None
    ds_xe = dao.load_xe(bien_so=bien_so_tra_cuu)

    # Ngày thay dổi theo lịch + load xe theo ngày + đếm xe theo ngày
    ngay_hien_tai = datetime.now().strftime("%d/%m/%Y")
    msg = request.args.get("msg")
    bien_so_tra_cuu = request.args.get("bien_so", "").strip().upper()
    xem_tat_ca = request.args.get("all") == "1"

    so_xe_hom_nay = dao.dem_xe_theo_ngay(ngay_hien_tai)
    xe_doi_chieu = dao.get_xe_by_bien_so(bien_so_tra_cuu) if bien_so_tra_cuu else None
    ds_xe = dao.load_nhan_xe_theo_ngay(
        ngay_nhan=ngay_hien_tai,
        bien_so=bien_so_tra_cuu,
        tat_ca=xem_tat_ca,
    )

    return render_template("tiepnhan.html",
                           msg=msg,
                           error=error,
                           bien_so_tra_cuu=bien_so_tra_cuu,
                           xe_doi_chieu=xe_doi_chieu,
                           ds_xe=ds_xe,
                           ngay_hien_tai=ngay_hien_tai,
                           so_xe_hom_nay=so_xe_hom_nay,
                           )

@app.route("/cap-nhat-trang-thai", methods=["POST"])
def cap_nhat_trang_thai():
    phieu_id = request.form.get("id", "").strip()
    phieu_sua_chua_id = request.form.get("phieu_sua_chua_id", "").strip()
    bien_so = request.form.get("bien_so", "").strip().upper()
    trang_thai = request.form.get("trang_thai", "Đang sửa chữa").strip()
    hanh_dong = request.form.get("hanh_dong", "cap_nhat").strip()

    dao.cap_nhat_trang_thai_2_phieu(
        trang_thai,
        phieu_tiep_nhan_id=phieu_id if phieu_id.isdigit() else None,
        bien_so=bien_so or None,
        phieu_sua_chua_id = phieu_sua_chua_id if phieu_sua_chua_id.isdigit() else None,
    )

    if request.form.get("nguon") == "suachua":
        if hanh_dong == "gui_thong_bao":
            thong_bao = f"Đã gửi thông báo cho xe {bien_so} qua Email — Trạng thái hiện tại: {trang_thai}."
        else:
            thong_bao = f"Đã cập nhật trạng thái xe {bien_so} thành: {trang_thai}."
        return redirect(url_for("phieu_sua_chua", bien_so=bien_so, msg=thong_bao))

    return redirect(url_for("tiepnhan", bien_so=bien_so))


@app.route("/phieu-sua-chua", methods=["GET", "POST"])
def phieu_sua_chua():
    bien_so = request.args.get("bien_so", "").strip().upper()
    msg = request.args.get("msg")
    error = None
    xe_ob = None

    ds_phieu_sua_chua = dao.load_phieu_sua_chua_by_bien_so(db.session, bien_so) if bien_so else []

    if bien_so:
        xe_ob = dao.get_phieu_tiep_nhan_by_bien_so(db.session ,bien_so)
        if not xe_ob:
            error = "Không tìm thấy thông tin xe trong danh sách tiếp nhận"

    if request.method == "POST":
        phieu_tiep_nhan_id = request.form.get("phieu_tiep_nhan_id", "").strip()
        linh_kien_id = request.form.getlist("linh_kien_id[]")
        so_luong = request.form.getlist("so_luong[]")
        tien_cong = request.form.getlist("tien_cong[]")
        ghi_chu = request.form.get("ghi_chu", "").strip()

        xe_ob = (
            db.session.query(PhieuTiepNhan)
            .filter(PhieuTiepNhan.id == int(phieu_tiep_nhan_id))
            .first()
            if phieu_tiep_nhan_id.isdigit()
            else None
        )

        if not xe_ob:
            error = "Không tìm thấy thông tin xe trong danh sách tiếp nhận"
        else:
            ds_chi_tiet = []
            for i, (lk_id, sl) in enumerate(zip(linh_kien_id, so_luong)):
                if lk_id and sl and str(sl).strip().isdigit() and int(sl) > 0:
                    tc_raw = tien_cong[i] if i < len(tien_cong) else 0
                    try:
                        tc_val = max(0.0, float(tc_raw)) if str(tc_raw).strip() != "" else 0.0
                    except (TypeError, ValueError):
                        tc_val = 0.0

                    ds_chi_tiet.append({
                        "linh_kien_id": int(lk_id),
                        "so_luong": int(sl),
                        "tien_cong": tc_val,
                    })

            if not ds_chi_tiet:
                error = "Vui lòng chọn ít nhất 1 hạng mục/linh kiện sửa chữa."
            else:
                ngay_lap = datetime.now().strftime("%d/%m/%Y")
                ok, result_msg = dao.luu_phieu_sua_chua(db.session,
                                                        xe_ob.id,
                                                        xe_ob.bien_so,
                                                        ngay_lap,
                                                        ds_chi_tiet,
                                                        ghi_chu=ghi_chu,
                )
                if ok:
                    return redirect(
                        url_for("phieu_sua_chua", bien_so=xe_ob.bien_so, msg=result_msg)
                    )
                error = result_msg

    # ds_linh_kien = [
    #     {
    #         "id": lk.id,
    #         "hang_muc": lk.hang_muc,
    #         "ten_linh_kien": lk.ten_linh_kien,
    #         "don_gia": lk.don_gia,
    #         "so_luong_ton_kho": lk.so_luong_ton_kho,
    #     }
    #     for lk in dao.load_linh_kien(db.session)
    # ]
    ds_linh_kien = [
        {
            "id": int(lk.id),
            "hang_muc": str(lk.hang_muc or ""),
            "ten_linh_kien": str(lk.ten_linh_kien or ""),
            "don_gia": float(lk.don_gia or 0),
            "so_luong_ton_kho": int(lk.so_luong_ton_kho or 0),
        }
        for lk in dao.load_linh_kien(db.session)
    ]

    return render_template(
        "suachua.html",
        bien_so=bien_so,
        xe_info=xe_ob,
        ds_linh_kien=ds_linh_kien,
        ds_phieu_sua_chua=ds_phieu_sua_chua,
        msg=msg,
        error=error,
    )
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        # seed_data()
    app.run(debug=True)





