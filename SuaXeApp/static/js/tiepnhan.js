
document.addEventListener("DOMContentLoaded", () => {
    const ngayInput = document.getElementById("ngay_nhan");
    const maPtnInput = document.getElementById("ma_ptn");
    if (!ngayInput || !maPtnInput) return;

    ngayInput.addEventListener("change", async () => {
        const ngay = encodeURIComponent(ngayInput.value.trim());
        try {
            const res = await fetch(`/api/ma-ptn-moi?ngay=${ngay}`);
            if (!res.ok) return;
            const data = await res.json();
            if (data.ma_ptn) maPtnInput.value = data.ma_ptn;
        } catch (e) {}
    });
});