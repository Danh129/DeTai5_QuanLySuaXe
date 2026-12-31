from datetime import datetime
from flask import render_template, request, redirect, url_for, jsonify
from SuaXeApp import utils


from SuaXeApp import app, db, dao
from SuaXeApp.models import PhieuTiepNhan, seed_data, generate_ma_ptn

app.jinja_env.filters["vnd"] = utils.format_vnd

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/ma-ptn-moi")
def api_ma_ptn_moi():
    ngay = request.args.get("ngay", "").strip()
    return jsonify({"ma_ptn": generate_ma_ptn(ngay)})

Max_Xe_Moi_Ngay = 30
TRANG_THAI_CHUA_XONG = (
    "Chờ sửa chữa",
    "Đang sửa chữa",
    "Đã sửa xong - Chờ thanh toán",
)
@app.route("/tiep-nhan", methods=["GET", "POST"])
def tiepnhan():
    msg = request.args.get("msg")
    error = request.args.get("error")
    ngay_hien_tai = datetime.now().strftime("%d/%m/%Y")

    if request.method == "POST":
        ten_khach = request.form.get("ten_khach", "").strip()
        bien_so_chuan = " ".join(request.form.get("bien_so", "").upper().split())
        loai_xe = request.form.get("loai_xe", "Xe máy").strip()
        ngay_nhan = request.form.get("ngay_nhan", "").strip() or ngay_hien_tai
        mo_ta_loi = request.form.get("mo_ta_loi", "").strip()

        so_xe_ngay_chon = dao.dem_xe_theo_ngay(ngay_nhan)
        phieu_ton_tai = (
            PhieuTiepNhan.query
            .filter(
                PhieuTiepNhan.bien_so == bien_so_chuan,
                PhieuTiepNhan.trang_thai.in_(TRANG_THAI_CHUA_XONG),
            )
            .first()
            if bien_so_chuan
            else None
        )

        if so_xe_ngay_chon >= Max_Xe_Moi_Ngay:
            error = f"Đã đủ giới hạn {Max_Xe_Moi_Ngay} xe trong ngày {ngay_nhan}, Từ chối tiếp nhận xe."
        elif not ten_khach or not bien_so_chuan or not mo_ta_loi:
            error = "Vui lòng nhập đầy đủ Tên khách hàng và Biển số xe và Mô tả lỗi."
        elif phieu_ton_tai:
            error = (
                f"Biển số xe {bien_so_chuan} không hợp lệ hoặc đang tồn tại "
                f"phiếu tiếp nhận chưa hoàn tất trên hệ thống."
            )
        else:
            phieu = dao.them_phieu_tiep_nhan(ten_khach, bien_so_chuan, loai_xe, ngay_nhan, mo_ta_loi)
            return redirect(url_for("tiepnhan", msg=f"Đã lưu phiếu {phieu.ma_ptn} cho xe {bien_so_chuan}"))


    ma_ptn_goi_y = generate_ma_ptn(ngay_hien_tai)
    tu_khoa_tra_cuu = request.args.get("bien_so", "").strip().upper()
    xem_tat_ca = request.args.get("all") == "1"

    so_xe_hom_nay = dao.dem_xe_theo_ngay(ngay_hien_tai)
    xe_doi_chieu = dao.get_xe_by_tu_khoa(tu_khoa_tra_cuu) if tu_khoa_tra_cuu else None
    ds_xe = dao.load_nhan_xe_theo_ngay(
        ngay_nhan=ngay_hien_tai,
        tu_khoa=tu_khoa_tra_cuu,
        tat_ca=xem_tat_ca,
    )

    ds_bien_so_goi_y = dao.get_ds_goi_y_tra_cuu(db.session, include_ma=False)
    return render_template(
        "tiepnhan.html",
        msg=msg,
        error=error,
        ma_ptn_goi_y=ma_ptn_goi_y,
        bien_so_tra_cuu=tu_khoa_tra_cuu,
        xe_doi_chieu=xe_doi_chieu,
        ds_xe=ds_xe,
        ds_bien_so_goi_y=ds_bien_so_goi_y,
        ngay_hien_tai=ngay_hien_tai,
        so_xe_hom_nay=so_xe_hom_nay,
        Max_xe=Max_Xe_Moi_Ngay,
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
    tu_khoa = request.args.get("bien_so", "").strip().upper()
    msg = request.args.get("msg")
    error = None
    xe_ob = None
    da_tinh_tien = False
    tong_tien_tinh = None

    ds_phieu_sua_chua = dao.load_phieu_sua_chua_by_bien_so(db.session, tu_khoa) if tu_khoa else []

    if tu_khoa:
        xe_ob = dao.get_phieu_tiep_nhan_by_tu_khoa(db.session, tu_khoa)
        if not xe_ob:
            error = "Không tìm thấy thông tin xe theo mã phiếu hoặc biển số"

    if request.method == "POST":
        action = request.form.get("action", "")
        da_tinh_tien_post = request.form.get("da_tinh_tien") == "1"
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
                gia_map = {
                    int(lk.id): float(lk.don_gia or 0)
                    for lk in dao.load_linh_kien(db.session)
                }
                tong_tien_tinh = sum(
                    gia_map.get(ct["linh_kien_id"], 0.0) * ct["so_luong"]
                    for ct in ds_chi_tiet
                )
                ds_phieu_sua_chua = dao.load_phieu_sua_chua_by_bien_so(db.session, xe_ob.bien_so)
                tu_khoa = xe_ob.bien_so

                if action == "tinh_tien":
                    da_tinh_tien = True
                    msg = f"Đã tính tiền tạm tính: {utils.format_vnd(tong_tien_tinh)}. Bạn có thể bấm Lưu phiếu."
                elif action == "luu_phieu":
                    if not da_tinh_tien_post:
                        error = "Vui lòng nhấn 'Tính tiền' trước khi lưu phiếu sửa chữa."
                    else:
                        ngay_lap = datetime.now().strftime("%d/%m/%Y")
                        ok, result_msg = dao.luu_phieu_sua_chua(
                            db.session,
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
                        da_tinh_tien = True
                else:
                    error = "Hành động không hợp lệ."

    ds_linh_kien = [
        {
            "id": int(lk.id),
            "category_id": int(getattr(lk, "category_id", 0) or 0),
            "hang_muc": str(lk.hang_muc or ""),
            "ten_linh_kien": str(lk.ten_linh_kien or ""),
            "don_gia": float(lk.don_gia or 0),
            "so_luong_ton_kho": int(lk.so_luong_ton_kho or 0),
        }
        for lk in dao.load_linh_kien(db.session)
    ]

    ds_goi_y_tra_cuu = dao.get_ds_goi_y_tra_cuu(db.session)
    return render_template(
        "suachua.html",
        bien_so=tu_khoa,
        xe_info=xe_ob,
        ds_linh_kien=ds_linh_kien,
        ds_phieu_sua_chua=ds_phieu_sua_chua,
        msg=msg,
        error=error,
        ds_goi_y_tra_cuu=ds_goi_y_tra_cuu,
        da_tinh_tien=da_tinh_tien,
        tong_tien_tinh=tong_tien_tinh,
    )

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        # seed_data()
    app.run(debug=True)





