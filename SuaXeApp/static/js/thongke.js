
document.addEventListener("DOMContentLoaded", () => {
    const cfg = window.THONG_KE_CONFIG;
    if (!cfg || typeof Chart === "undefined") return;

    const doanhThuData = cfg.doanhThu || [];
    const loaiXeData = cfg.loaiXe || [];
    const loiData = cfg.loi || [];

    const elDoanhThu = document.getElementById("chartDoanhThu");
    if (elDoanhThu) {
        new Chart(elDoanhThu, {
            type: "bar",
            data: {
                labels: doanhThuData.map((x) => x.nhan),
                datasets: [
                    {
                        label: "Doanh thu (VNĐ)",
                        data: doanhThuData.map((x) => x.doanh_thu),
                        backgroundColor: "#0d6efd",
                        borderRadius: 0,
                    },
                ],
            },
            options: {
                responsive: true,
                scales: { y: { beginAtZero: true } },
            },
        });
    }

    const elLoaiXe = document.getElementById("chartLoaiXe");
    if (elLoaiXe) {
        new Chart(elLoaiXe, {
            type: "doughnut",
            data: {
                labels: loaiXeData.map((x) => x.ten_loai_xe),
                datasets: [
                    {
                        data: loaiXeData.map((x) => x.so_luot),
                        backgroundColor: ["#0d6efd", "#3d8bfd", "#6ea8fe", "#9ec5fe", "#0a58ca"],
                    },
                ],
            },
            options: { responsive: true },
        });
    }

    const elLoi = document.getElementById("chartLoi");
    if (elLoi) {
        new Chart(elLoi, {
            type: "bar",
            data: {
                labels: loiData.map((x) => x.ten_loi),
                datasets: [
                    {
                        label: "Số lần",
                        data: loiData.map((x) => x.so_lan),
                        backgroundColor: "#3d8bfd",
                        borderRadius: 0,
                    },
                ],
            },
            options: {
                indexAxis: "y",
                responsive: true,
                scales: { x: { beginAtZero: true, ticks: { stepSize: 1 } } },
            },
        });
    }
});