    setInterval(() => {
        document.getElementById('clock').innerText = new Date().toLocaleTimeString('vi-VN');
    }, 1000);

    function loadKitchenData() {
        fetch('/api/kitchen/orders')
        .then(r => r.json())
        .then(data => {
            const board = document.getElementById('kitchen-board');
            const badge = document.getElementById('queue-badge');

            if (data.length > 0) {
                badge.style.display = 'block';
                badge.innerText = data.length;
            } else {
                badge.style.display = 'none';
            }

            if (data.length === 0) {
                board.innerHTML = `
                    <div class="col-12 text-center text-muted mt-5 opacity-50">
                        <i class="fas fa-check-circle fa-4x mb-3 text-success"></i>
                        <h4>Tất cả đơn hàng đã hoàn tất!</h4>
                        <p>Hãy thư giãn một chút.</p>
                    </div>`;
                return;
            }

            let html = '';
            data.forEach(order => {
                html += `
                <div class="col-md-6 col-xl-4">
                    <div class="ticket-card">
                        <div class="ticket-header">
                            <div class="d-flex justify-content-between align-items-center mb-1">
                                <h5 class="fw-bold m-0 text-dark"><i class="fas fa-chair me-2 text-warning"></i>${order.desk_name}</h5>
                                <span class="badge bg-light text-dark border">${order.order_time}</span>
                            </div>
                        </div>
                        <div class="ticket-body">
                            <table class="table table-ticket table-hover mb-0 w-100">
                                <thead class="table-light">
                                    <tr>
                                        <th class="ps-3">Tên món & Ghi chú</th>
                                        <th class="text-center" style="width: 50px;">SL</th>
                                        <th class="text-end pe-3" style="width: 100px;">Hành động</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    ${order.items.map(item => `
                                        <tr>
                                            <td class="ps-3">
                                                <div class="fw-bold text-dark">${item.product_name}</div>
                                                ${item.note ? `<div class="text-danger small fst-italic"><i class="fas fa-pen me-1"></i>${item.note}</div>` : ''}
                                            </td>
                                            <td class="text-center fw-bold fs-5">${item.quantity}</td>
                                            <td class="text-end pe-3">
                                                ${renderActionButton(order.desk_id, item.product_id, item.status)}
                                            </td>
                                        </tr>
                                    `).join('')}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>`;
            });
            board.innerHTML = html;
        });
    }

    function renderActionButton(deskId, prodId, status) {
        if (status === 'PENDING') {
            return `<button class="btn btn-danger btn-sm w-100 fw-bold btn-cook"
                            onclick="updateStatus(${deskId}, ${prodId}, 'COOKING')">
                        <i class="fas fa-fire me-1"></i> NẤU
                    </button>`;
        } else if (status === 'COOKING') {
            return `<button class="btn btn-warning btn-sm w-100 fw-bold"
                            onclick="updateStatus(${deskId}, ${prodId}, 'DONE')">
                        <i class="fas fa-check me-1"></i> XONG
                    </button>`;
        }
        return `<span class="badge bg-success">Hoàn tất</span>`;
    }

    function updateStatus(deskId, prodId, newStatus) {
        fetch('/api/kitchen/update-status', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ desk_id: deskId, product_id: prodId, status: newStatus })
        })
        .then(r => r.json())
        .then(d => {
            if(d.success) loadKitchenData();
        });
    }

    loadKitchenData();
    setInterval(loadKitchenData, 3000);