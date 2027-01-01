import csv
import io
from datetime import date, datetime
from decimal import Decimal

from flask import Response, jsonify, redirect, render_template, request, url_for

from SuaXeApp import app, dao, login, utils
from SuaXeApp.models import RoleEnum

app.jinja_env.filters["vnd"] = utils.format_vnd

TRANG_THAI_CHUA_XONG = dao.TRANG_THAI_SUA_CHUA_HOP_LE
VIETQR_CONFIG = {
    "BANK_ID": "MB",
    "ACCOUNT_NO": "0123456789",
    "ACCOUNT_NAME": "TRUNG TAM SUA XE",
    "TEMPLATE": "compact2",
}

@login.user_loader
def load_user(user_id):
    return dao.get_user_by_id(user_id)


@app.context_processor
def common_attribute():
    return {
        "Max_xe": dao.get_max_xe_moi_ngay(),
        "RoleEnum": RoleEnum,
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/ma-ptn-moi")
def api_ma_ptn_moi():
    ngay = request.args.get("ngay", "").strip()
    return jsonify({"ma_ptn": dao.generate_ma_ptn(ngay)})


@app.route("/tiep-nhan", methods=["GET", "POST"])
def tiepnhan():
    msg = request.args.get("msg")
    error = request.args.get("error")
    ngay_hien_tai = datetime.now().strftime("%d/%m/%Y")
    max_xe = dao.get_max_xe_moi_ngay()

    if request.method == "POST":
        ten_khach = request.form.get("ten_khach", "").strip()
        bien_so_chuan = " ".join(request.form.get("bien_so", "").upper().split())
        loai_xe = request.form.get("loai_xe", "Xe máy").strip()
        ngay_nhan = request.form.get("ngay_nhan", "").strip() or ngay_hien_tai
        mo_ta_loi = request.form.get("mo_ta_loi", "").strip()

        so_xe_ngay_chon = dao.dem_xe_theo_ngay(ngay_nhan)
        phieu_ton_tai = dao.kiem_tra_xe_chua_hoan_tat(
            bien_so_chuan, TRANG_THAI_CHUA_XONG
        )

        if so_xe_ngay_chon >= max_xe:
            error = f"Đã đủ giới hạn {max_xe} xe trong ngày {ngay_nhan}, từ chối tiếp nhận xe."
        elif not ten_khach or not bien_so_chuan or not mo_ta_loi:
            error = "Vui lòng nhập đầy đủ Tên khách hàng, Biển số xe và Mô tả lỗi."
        elif phieu_ton_tai:
            error = (
                f"Biển số xe {bien_so_chuan} đang tồn tại phiếu tiếp nhận "
                f"({phieu_ton_tai.maPTN}) chưa hoàn tất trên hệ thống."
            )
        else:
            try:
                phieu = dao.them_phieu_tiep_nhan(
                    ten_khach, bien_so_chuan, loai_xe, ngay_nhan, mo_ta_loi
                )
                return redirect(
                    url_for(
                        "tiepnhan",
                        msg=f"Đã lưu phiếu {phieu.maPTN} cho xe {bien_so_chuan}",
                    )
                )
            except Exception as e:
                error = f"Không thể lưu phiếu tiếp nhận: {e}"

    ma_ptn_goi_y = dao.generate_ma_ptn(ngay_hien_tai)
    tu_khoa_tra_cuu = request.args.get("bien_so", "").strip().upper()
    xem_tat_ca = request.args.get("all") == "1"

    so_xe_hom_nay = dao.dem_xe_theo_ngay(ngay_hien_tai)
    ptn_doi_chieu = (
        dao.get_phieu_tiep_nhan_by_tu_khoa(tu_khoa_tra_cuu) if tu_khoa_tra_cuu else None
    )
    xe_doi_chieu = dao.phieu_tiep_nhan_to_view(ptn_doi_chieu)

    ds_xe = dao.load_nhan_xe_theo_ngay(
        ngay_nhan=ngay_hien_tai,
        tu_khoa=tu_khoa_tra_cuu,
        tat_ca=xem_tat_ca,
        an_da_hoan_tat=True,
    )
    ds_bien_so_goi_y = dao.get_ds_goi_y_tra_cuu(include_ma=False)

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
        Max_xe=max_xe,
    )


@app.route("/cap-nhat-trang-thai", methods=["POST"])
def cap_nhat_trang_thai():
    ma_ptn = request.form.get("id", "").strip().upper()
    ma_psc = request.form.get("phieu_sua_chua_id", "").strip().upper()
    bien_so = request.form.get("bien_so", "").strip().upper()
    trang_thai = request.form.get("trang_thai", dao.TT_DANG_SUA).strip()
    hanh_dong = request.form.get("hanh_dong", "cap_nhat").strip()

    ok, result_msg = dao.cap_nhat_trang_thai_2_phieu(
        trang_thai,
        ma_ptn=ma_ptn or None,
        bien_so=bien_so or None,
        ma_psc=ma_psc or None,
    )
    target_ref = ma_ptn or bien_so

    if request.form.get("nguon") == "suachua":
        if not ok:
            return redirect(
                url_for("phieu_sua_chua", bien_so=target_ref, error=result_msg)
            )
        if hanh_dong == "gui_thong_bao":
            thong_bao = (
                f"Đã gửi thông báo cho xe {bien_so} qua Email — "
                f"Trạng thái hiện tại: {trang_thai}."
            )
        else:
            thong_bao = f"Đã cập nhật trạng thái xe {bien_so} thành: {trang_thai}."
        return redirect(url_for("phieu_sua_chua", bien_so=target_ref, msg=thong_bao))

    if not ok:
        return redirect(url_for("tiepnhan", bien_so=target_ref, error=result_msg))
    return redirect(url_for("tiepnhan", bien_so=target_ref, msg=result_msg))


@app.route("/phieu-sua-chua", methods=["GET", "POST"])
def phieu_sua_chua():
    tu_khoa = request.args.get("bien_so", "").strip().upper()
    msg = request.args.get("msg")
    error = request.args.get("error")
    xe_info = None
    da_tinh_tien = False
    tong_tien_tinh = None

    ds_phieu_sua_chua = (
        dao.load_phieu_sua_chua_by_tu_khoa(tu_khoa) if tu_khoa else []
    )

    if tu_khoa:
        ptn = dao.get_phieu_tiep_nhan_by_tu_khoa(tu_khoa)
        xe_info = dao.phieu_tiep_nhan_to_view(ptn)
        if not xe_info and not error:
            error = "Không tìm thấy thông tin xe theo mã phiếu hoặc biển số."

    if request.method == "POST":
        action = request.form.get("action", "")
        da_tinh_tien_post = request.form.get("da_tinh_tien") == "1"
        ma_ptn = request.form.get("phieu_tiep_nhan_id", "").strip().upper()
        hang_muc_list = request.form.getlist("hang_muc[]")
        linh_kien_list = request.form.getlist("linh_kien_id[]")
        so_luong_list = request.form.getlist("so_luong[]")
        tien_cong_list = request.form.getlist("tien_cong[]")
        ghi_chu = request.form.get("ghi_chu", "").strip()

        ptn = dao.get_phieu_tiep_nhan_by_ma(ma_ptn)
        xe_info = dao.phieu_tiep_nhan_to_view(ptn)

        if not ptn:
            error = "Không tìm thấy thông tin xe trong danh sách tiếp nhận."
        else:
            tu_khoa = ptn.maPTN
            ds_phieu_sua_chua = dao.load_phieu_sua_chua_by_tu_khoa(ptn.maPTN)
            co_the_lap, ly_do_khoa, _, _ = dao.kiem_tra_co_the_lap_psc(ptn.maPTN)

            if not co_the_lap:
                error = ly_do_khoa
            else:
                max_len = max(
                    len(hang_muc_list),
                    len(linh_kien_list),
                    len(so_luong_list),
                    len(tien_cong_list),
                    0,
                )
                ds_chi_tiet = []
                for i in range(max_len):
                    hm = hang_muc_list[i].strip() if i < len(hang_muc_list) else ""
                    ma_lk = linh_kien_list[i].strip() if i < len(linh_kien_list) else ""
                    sl_raw = so_luong_list[i].strip() if i < len(so_luong_list) else "0"
                    sl = int(sl_raw) if sl_raw.isdigit() else 0
                    tc_val = dao.to_decimal(
                        tien_cong_list[i] if i < len(tien_cong_list) else 0
                    )

                    if (ma_lk and sl > 0) or (hm and tc_val > 0):
                        ds_chi_tiet.append(
                            {
                                "hang_muc": hm,
                                "ma_lk": ma_lk,
                                "so_luong": sl,
                                "tien_cong": tc_val,
                            }
                        )

                if not ds_chi_tiet:
                    error = "Vui lòng chọn ít nhất 1 hạng mục/linh kiện sửa chữa."
                else:
                    gia_map = {
                        lk.maLK: Decimal(lk.donGia or 0) for lk in dao.load_linh_kien()
                    }
                    tong_tien_tinh = sum(
                        (
                            gia_map.get(ct["ma_lk"], Decimal("0"))
                            * Decimal(ct["so_luong"])
                            + ct["tien_cong"]
                            for ct in ds_chi_tiet
                        ),
                        Decimal("0"),
                    )

                    if action == "tinh_tien":
                        da_tinh_tien = True
                        msg = (
                            f"Đã tính tiền tạm tính: {utils.format_vnd(tong_tien_tinh)}. "
                            f"Bạn có thể bấm Lưu phiếu."
                        )
                    elif action == "luu_phieu":
                        if not da_tinh_tien_post:
                            error = "Vui lòng nhấn 'Tính tiền' trước khi lưu phiếu sửa chữa."
                        else:
                            ok, result_msg = dao.luu_phieu_sua_chua(
                                ptn.maPTN, ds_chi_tiet, ghi_chu=ghi_chu
                            )
                            if ok:
                                return redirect(
                                    url_for(
                                        "phieu_sua_chua",
                                        bien_so=ptn.maPTN,
                                        msg=result_msg,
                                    )
                                )
                            error = result_msg
                            da_tinh_tien = True
                    else:
                        error = "Hành động không hợp lệ."

    co_the_lap_psc = True
    ly_do_khoa_psc = ""
    ma_psc_cu = None
    ma_hd_lien_quan = None
    if xe_info:
        co_the_lap_psc, ly_do_khoa_psc, ma_psc_cu, ma_hd_lien_quan = (
            dao.kiem_tra_co_the_lap_psc(xe_info["ma_ptn"])
        )

    ds_linh_kien = dao.load_linh_kien_for_ui()
    ds_danh_muc_loi = dao.load_danh_muc_loi_for_ui()
    ds_goi_y_tra_cuu = dao.get_ds_goi_y_tra_cuu(
        include_ma=True, chi_chua_hoan_tat=True
    )

    return render_template(
        "suachua.html",
        bien_so=tu_khoa,
        xe_info=xe_info,
        ds_linh_kien=ds_linh_kien,
        ds_phieu_sua_chua=ds_phieu_sua_chua,
        ds_danh_muc_loi=ds_danh_muc_loi,
        msg=msg,
        error=error,
        ds_goi_y_tra_cuu=ds_goi_y_tra_cuu,
        da_tinh_tien=da_tinh_tien,
        tong_tien_tinh=tong_tien_tinh,
        co_the_lap_psc=co_the_lap_psc,
        ly_do_khoa_psc=ly_do_khoa_psc,
        ma_psc_cu=ma_psc_cu,
        ma_hd_lien_quan=ma_hd_lien_quan,
    )


# ==============================================================================
# UC04: THỐNG KÊ & BÁO CÁO
# ==============================================================================
def _lay_tham_so_thong_ke(src):
    hom_nay = date.today()
    dau_nam = date(hom_nay.year, 1, 1)

    tu_ngay_str = (src.get("tu_ngay") or "").strip()
    den_ngay_str = (src.get("den_ngay") or "").strip()
    nam_str = (src.get("nam") or "").strip()
    period = (src.get("period") or "month").strip()

    tu_ngay = dao.parse_ngay(tu_ngay_str).date() if tu_ngay_str else dau_nam
    den_ngay = dao.parse_ngay(den_ngay_str).date() if den_ngay_str else hom_nay
    if tu_ngay > den_ngay:
        tu_ngay, den_ngay = den_ngay, tu_ngay

    nam = int(nam_str) if nam_str.isdigit() else hom_nay.year
    period = "quarter" if period == "quarter" else "month"
    return tu_ngay, den_ngay, nam, period


@app.route("/thong-ke", methods=["GET", "POST"])
def thong_ke():
    msg = request.args.get("msg")
    error = request.args.get("error")

    src = request.form if request.method == "POST" else request.args
    tu_ngay, den_ngay, nam, period = _lay_tham_so_thong_ke(src)

    tong_quan = dao.thong_ke_tong_quan(tu_ngay, den_ngay)
    ds_doanh_thu = dao.stats_doanh_thu_theo_ky(nam=nam, period=period)
    ds_loai_xe = dao.stats_ty_le_loai_xe(tu_ngay, den_ngay)
    ds_loi = dao.stats_tan_suat_loi(tu_ngay, den_ngay)
    ds_linh_kien_sd = dao.stats_linh_kien_tieu_thu(tu_ngay, den_ngay)

    if request.method == "POST" and request.form.get("action") == "luu_bao_cao":
        loai_bc = request.form.get("loai_bao_cao", "").strip() or (
            f"Báo cáo tổng hợp năm {nam} ({'Theo quý' if period == 'quarter' else 'Theo tháng'})"
        )
        try:
            bc = dao.luu_bao_cao_thong_ke(
                loai_bao_cao=loai_bc,
                tu_ngay=tu_ngay,
                den_ngay=den_ngay,
                du_lieu={
                    "tong_quan": tong_quan,
                    "doanh_thu": ds_doanh_thu,
                    "loai_xe": ds_loai_xe,
                    "tan_suat_loi": ds_loi,
                },
            )
            return redirect(
                url_for(
                    "thong_ke",
                    tu_ngay=tu_ngay.strftime("%Y-%m-%d"),
                    den_ngay=den_ngay.strftime("%Y-%m-%d"),
                    nam=nam,
                    period=period,
                    msg=f"Đã lưu báo cáo {bc.maBaoCao} vào cơ sở dữ liệu.",
                )
            )
        except Exception as e:
            error = f"Không thể lưu báo cáo: {e}"

    lich_su_bc = dao.load_lich_su_bao_cao(limit=10)
    nam_hien_tai = date.today().year
    ds_nam = list(range(nam_hien_tai - 3, nam_hien_tai + 2))

    return render_template(
        "thongke.html",
        msg=msg,
        error=error,
        tu_ngay=tu_ngay.strftime("%Y-%m-%d"),
        den_ngay=den_ngay.strftime("%Y-%m-%d"),
        nam=nam,
        period=period,
        ds_nam=ds_nam,
        tong_quan=tong_quan,
        ds_doanh_thu=ds_doanh_thu,
        ds_loai_xe=ds_loai_xe,
        ds_loi=ds_loi,
        ds_linh_kien_sd=ds_linh_kien_sd,
        lich_su_bc=lich_su_bc,
    )


@app.route("/thong-ke/xuat-csv")
def xuat_bao_cao_csv():
    tu_ngay, den_ngay, nam, period = _lay_tham_so_thong_ke(request.args)
    ds_doanh_thu = dao.stats_doanh_thu_theo_ky(nam=nam, period=period)
    ds_loai_xe = dao.stats_ty_le_loai_xe(tu_ngay, den_ngay)
    ds_loi = dao.stats_tan_suat_loi(tu_ngay, den_ngay)

    buf = io.StringIO()
    writer = csv.writer(buf)

    writer.writerow([f"BAO CAO DOANH THU NAM {nam}"])
    writer.writerow(
        ["Ky", "So hoa don", "Truoc thue (VND)", "VAT (VND)", "Tong thanh toan (VND)"]
    )
    for r in ds_doanh_thu:
        writer.writerow(
            [
                r["nhan"],
                r["so_hoa_don"],
                int(r["truoc_thue"]),
                int(r["vat"]),
                int(r["doanh_thu"]),
            ]
        )

    writer.writerow([])
    writer.writerow([f"TY LE LOAI XE ({tu_ngay} den {den_ngay})"])
    writer.writerow(["Ma loai xe", "Ten loai xe", "So luot", "Ty le (%)"])
    for r in ds_loai_xe:
        writer.writerow([r["ma_loai_xe"], r["ten_loai_xe"], r["so_luot"], r["ty_le"]])

    writer.writerow([])
    writer.writerow([f"TAN SUAT LOI THUONG GAP ({tu_ngay} den {den_ngay})"])
    writer.writerow(
        ["Ma loi", "Ten loi", "So lan", "Ty le (%)", "Tong tien cong (VND)"]
    )
    for r in ds_loi:
        writer.writerow(
            [
                r["ma_loi"],
                r["ten_loi"],
                r["so_lan"],
                r["ty_le"],
                int(r["tong_tien_cong"]),
            ]
        )

    csv_bytes = ("\ufeff" + buf.getvalue()).encode("utf-8")
    ten_file = f"BaoCao_SuaXe_{nam}_{tu_ngay}_{den_ngay}.csv"
    return Response(
        csv_bytes,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={ten_file}"},
    )


# ==============================================================================
# UC03: THANH TOÁN & LẬP HÓA ĐƠN
# ==============================================================================
@app.route("/thanh-toan", methods=["GET", "POST"])
def thanh_toan():
    msg = request.args.get("msg")
    error = request.args.get("error")
    tu_khoa = (request.args.get("q") or "").strip()
    ma_psc_chon = (request.args.get("ma_psc") or "").strip().upper()
    ma_hd_xem = (request.args.get("ma_hd") or "").strip().upper()

    if request.method == "POST":
        ma_psc_post = (request.form.get("ma_psc") or "").strip().upper()
        phuong_thuc = (request.form.get("phuong_thuc") or "Tiền mặt").strip()
        tien_khach_dua = request.form.get("tien_khach_dua", "0")
        ty_le_vat = request.form.get("ty_le_vat", "10")

        ok, text, ma_hd_moi = dao.lap_hoa_don(
            ma_psc=ma_psc_post,
            phuong_thuc=phuong_thuc,
            tien_khach_dua_raw=tien_khach_dua,
            ty_le_vat_raw=ty_le_vat,
        )
        if ok and ma_hd_moi:
            return redirect(url_for("thanh_toan", ma_hd=ma_hd_moi, msg=text))
        if ma_hd_moi:
            return redirect(url_for("thanh_toan", ma_hd=ma_hd_moi, error=text))
        error = text
        ma_psc_chon = ma_psc_post

    hoa_don = dao.get_chi_tiet_hoa_don(ma_hd_xem) if ma_hd_xem else None
    phieu_chon = None
    if not hoa_don and ma_psc_chon:
        phieu_chon = dao.get_chi_tiet_thanh_toan(ma_psc_chon)
        if phieu_chon:
            if phieu_chon["da_thanh_toan"] and phieu_chon["ma_hd"]:
                hoa_don = dao.get_chi_tiet_hoa_don(phieu_chon["ma_hd"])
                phieu_chon = None
            elif not phieu_chon["duoc_thanh_toan"]:
                if not error:
                    error = (
                        f"Phiếu {phieu_chon['ma_psc']} đang ở trạng thái "
                        f"'{phieu_chon['trang_thai']}'. Chỉ được thanh toán khi "
                        f"đã chuyển sang '{dao.TT_CHO_THANH_TOAN}'."
                    )
                phieu_chon = None
        elif not error:
            error = f"Không tìm thấy phiếu sửa chữa '{ma_psc_chon}'."

    ds_cho_tt = dao.load_ds_psc_cho_thanh_toan(tu_khoa=tu_khoa)
    lich_su_hd = dao.load_lich_su_hoa_don(limit=15)
    ma_hd_goi_y = dao.generate_ma_hd()

    return render_template(
        "thanhtoan.html",
        msg=msg,
        error=error,
        tu_khoa=tu_khoa,
        phieu_chon=phieu_chon,
        hoa_don=hoa_don,
        ds_cho_tt=ds_cho_tt,
        lich_su_hd=lich_su_hd,
        ma_hd_goi_y=ma_hd_goi_y,
        vietqr_cfg=VIETQR_CONFIG,
    )


if __name__ == "__main__":
    app.run(debug=True)