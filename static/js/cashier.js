setInterval(() => {
    document.getElementById('clock').innerText = new Date().toLocaleTimeString('vi-VN');
}, 1000);

let currentDeskId = null;
let currentSubtotal = 0;

function loadQueue() {
    fetch('/api/cashier/queue')
    .then(r => r.json())
    .then(data => {
        const board = document.getElementById('cashier-board');
        const badge = document.getElementById('queue-badge');

        const requestCount = data.filter(item => item.is_requested).length;

        if (requestCount > 0) {
            badge.style.display = 'block';
            badge.innerText = requestCount;
        } else {
            badge.style.display = 'none';
        }

        if(data.length === 0) {
            board.innerHTML = `
                <div class="col-12 text-center text-muted mt-5 opacity-50">
                    <i class="fas fa-utensils fa-4x mb-3"></i>
                    <h4>Hiện chưa có bàn nào cần thanh toán</h4>
                    <p>Vui lòng đợi yêu cầu từ nhân viên phục vụ...</p>
                </div>`;
            return;
        }

        let html = '';
        data.forEach(item => {
            let statusBadge = '';
            let cardBorderClass = '';
            let btnClass = '';
            let btnText = '';

            if (item.is_requested) {
                statusBadge = `<span class="badge bg-danger animate__animated animate__pulse animate__infinite"><i class="fas fa-bell me-1"></i> KHÁCH GỌI THANH TOÁN</span>`;
                cardBorderClass = 'border-danger border-3';
                btnClass = 'btn-danger';
                btnText = 'XỬ LÝ NGAY';
            } else {
                statusBadge = `<span class="badge bg-success text-white"><i class="fas fa-utensils me-1"></i> Đang dùng bữa</span>`;
                cardBorderClass = 'border-success border-3';
                btnClass = 'btn-outline-success';
                btnText = 'Thanh toán tại quầy';
            }

            html += `
            <div class="col-md-4 col-lg-3">
                <div class="bill-card p-3 h-100 ${cardBorderClass}" onclick="processDesk(${item.desk_id})">
                    <div class="d-flex justify-content-between align-items-center mb-3">
                        <h5 class="fw-bold m-0 text-dark"><i class="fas fa-chair me-2"></i>${item.desk_name}</h5>
                    </div>

                    <div class="mb-2 text-center">
                        ${statusBadge}
                    </div>

                    <div class="text-muted small mb-1">Giờ vào: <strong>${item.time}</strong></div>
                    <div class="border-top my-3"></div>
                    <div class="text-end">
                        <div class="small text-muted">Tạm tính</div>
                        <div class="bill-amount">${item.total.toLocaleString()} đ</div>
                    </div>
                    <button class="btn ${btnClass} btn-sm w-100 mt-3 fw-bold">${btnText}</button>
                </div>
            </div>`;
        });
        board.innerHTML = html;
    });
}

function processDesk(deskId) {
    currentDeskId = deskId;
    fetch('/api/get-bill', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ desk_id: deskId })
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            const bill = data.bill;
            currentSubtotal = bill.total_money;

            document.getElementById('bill-desk').innerText = bill.desk_name;
            document.getElementById('bill-date').innerText = bill.created_date;
            const list = document.getElementById('bill-items');
            list.innerHTML = '';
            bill.details.forEach(item => {
                list.innerHTML += `
                    <tr>
                        <td class="text-start ps-0">${item.name}</td>
                        <td class="text-end pe-0">${item.quantity} x ${item.price.toLocaleString()}</td>
                        <td class="text-end fw-bold pe-0">${item.amount.toLocaleString()}</td>
                    </tr>`;
            });

            if (currentSubtotal > 500000) {
                document.getElementById('input-discount').value = 5;
                document.getElementById('input-discount').style.backgroundColor = "#d1e7dd";
            } else {
                document.getElementById('input-discount').value = 0;
                document.getElementById('input-discount').style.backgroundColor = "white";
            }

            calculateTotal();
            new bootstrap.Modal(document.getElementById('paymentModal')).show();
        } else { alert("Lỗi: " + data.message); }
    });
}

function calculateTotal() {

    let discountPercent = parseFloat(document.getElementById('input-discount').value) || 0;
    document.getElementById('print-discount').innerText = discountPercent + "%";

    let discountAmount = currentSubtotal * (discountPercent / 100);
    let afterDiscount = currentSubtotal - discountAmount;

    let vatAmount = afterDiscount * 0.10;
    let finalTotal = afterDiscount + vatAmount;

    document.getElementById('bill-subtotal').innerText = currentSubtotal.toLocaleString() + ' đ';
    document.getElementById('bill-vat').innerText = vatAmount.toLocaleString('vi-VN', {maximumFractionDigits: 0}) + ' đ';
    document.getElementById('bill-final').innerText = finalTotal.toLocaleString('vi-VN', {maximumFractionDigits: 0}) + ' đ';
}

function confirmPayment() {
    if (!currentDeskId) return;
    if(!confirm("Xác nhận đã thu tiền và ĐÓNG bàn này?")) return;

    const method = document.querySelector('input[name="payMethod"]:checked').value;
    const discount = document.getElementById('input-discount').value;

    const btn = document.querySelector('#paymentModal .btn-success');
    btn.disabled = true; btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Đang xử lý...';

    fetch('/api/pay', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            desk_id: currentDeskId,
            method: method,
            discount: discount
        })
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            bootstrap.Modal.getInstance(document.getElementById('paymentModal')).hide();
            loadQueue();
        } else { alert(data.message); }


        btn.disabled = false; btn.innerHTML = '<i class="fas fa-check-circle me-2"></i> THANH TOÁN XONG';
    });
}


loadQueue();
setInterval(loadQueue, 3000);