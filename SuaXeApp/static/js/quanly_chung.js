// [UC5] Hàm dùng chung cho linhkien.js và quydinh.js
const QuanLy = {
  // Thông báo cùng kiểu alert với các trang hiện có
  thongBao(noiDung, loai = "success") {
    const box = document.createElement("div");
    box.className = `alert alert-${loai} alert-dismissible fade show`;
    box.textContent = noiDung;
    const nut = document.createElement("button");
    nut.type = "button";
    nut.className = "btn-close";
    nut.dataset.bsDismiss = "alert";
    box.appendChild(nut);
    document.getElementById("khu-thong-bao").replaceChildren(box);
    box.scrollIntoView({ block: "nearest" });
  },

  async api(url, method = "GET", body) {
    try {
      const res = await fetch(url, {
        method,
        headers: body ? { "Content-Type": "application/json" } : {},
        body: body ? JSON.stringify(body) : undefined,
      });
      const data = await res.json();
      return { ...data, success: res.ok && data.success, status: res.status };
    } catch (e) {
      return { success: false, errors: {}, message: "Không nhận được phản hồi hợp lệ từ máy chủ." };
    }
  },

  hienLoi(form, errors = {}, thongDiepChung = "") {
    form.querySelectorAll("[name]").forEach((input) => {
      const loi = errors[input.name];
      input.classList.toggle("is-invalid", Boolean(loi));
      const feedback = input.parentElement.querySelector(".invalid-feedback");
      if (feedback) feedback.textContent = loi || "";
    });
    const chung = form.querySelector(".loi-chung");
    chung.textContent = thongDiepChung;
    chung.classList.toggle("d-none", !thongDiepChung);
    form.querySelector(".is-invalid")?.focus();
  },
};
