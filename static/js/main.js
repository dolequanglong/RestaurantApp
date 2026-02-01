const urlParams = new URLSearchParams(window.location.search);
const currentDeskId = urlParams.get('desk_id');

function selectTable(id) {
    window.location.href = `/?desk_id=${id}`;
}

function addToCart(productId) {

    fetch('/api/add-to-cart', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ desk_id: currentDeskId, product_id: productId })
    })
    .then(r => r.json())
    .then(d => {
        if(d.success) {
            location.reload();
        } else {

            alert("Lỗi: " + d.message);
        }
    })
    .catch(err => alert("Lỗi kết nối: " + err));
}

function updateQuantity(pid, change) {
    fetch('/api/update-quantity', {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ desk_id: currentDeskId, product_id: pid, change: change })
    })
    .then(r => r.json())
    .then(d => {
        if(d.success) location.reload();
    });
}

function triggerKitchenProcess() {
    if (!currentDeskId) return;

    const rows = document.querySelectorAll('.cart-item-row');
    let hasNewItems = false;
    rows.forEach(r => {
        if(parseInt(r.getAttribute('data-waiting-qty')) > 0) hasNewItems = true;
    });

    if (!hasNewItems) return alert("Không có món mới để gửi bếp!");

    fetch('/api/send-order', {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ desk_id: currentDeskId })
    })
    .then(r => r.json())
    .then(d => {
        if(d.success) {
            alert("Đã gửi thực đơn xuống bếp!");
            location.reload();
        }
    });
}

let lastOrderHash = "";

if (currentDeskId) {
    fetch('/api/check-order-change', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ desk_id: currentDeskId, current_hash: "" })
    })
    .then(r => r.json())
    .then(d => { lastOrderHash = d.new_hash; });

    setInterval(() => {
        fetch('/api/kitchen-tick', { method: 'POST' })
        .then(r => r.json())
        .then(data => {
            updateBellBadge(data.unread_count);
        });

        if (currentDeskId) {
            fetch('/api/check-order-change', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ desk_id: currentDeskId, current_hash: lastOrderHash })
            })
            .then(r => r.json())
            .then(data => {
                if (data.changed && lastOrderHash !== "") {
                    console.log("Phát hiện thay đổi trạng thái món -> Reload trang");
                    location.reload();
                }
                lastOrderHash = data.new_hash;
            });
        }
    }, 2000);
}

function updateBellBadge(count) {
    const badge = document.getElementById('bell-badge');
    const bellIcon = document.getElementById('bell-icon');

    if (badge && bellIcon) {
        if (count > 0) {
            badge.innerText = count;
            badge.style.display = 'block';
            bellIcon.classList.add('bell-shake');
        } else {
            badge.style.display = 'none';
            bellIcon.classList.remove('bell-shake');
        }
    }
}

function toggleNotifications() {
    fetch('/api/get-notifications', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            const list = document.getElementById('notification-list');
            if (list) {
                list.innerHTML = '';
                if (data.notifications.length === 0) {
                    list.innerHTML = '<li><span class="dropdown-item text-muted">Không có thông báo</span></li>';
                } else {
                    data.notifications.forEach(n => {
                        const bgClass = n.is_read ? '' : 'bg-light fw-bold';
                        list.innerHTML += `
                            <li>
                                <a class="dropdown-item ${bgClass}" href="#">
                                    <div class="d-flex justify-content-between">
                                        <small class="text-muted">${n.time}</small>
                                        ${!n.is_read ? '<span class="badge bg-primary p-1 rounded-circle" style="width:8px;height:8px;"> </span>' : ''}
                                    </div>
                                    <span>${n.content}</span>
                                </a>
                            </li>
                            <li><hr class="dropdown-divider m-0"></li>
                        `;
                    });
                }
            }
            updateBellBadge(0);
        }
    });
}

function openNoteModal(productId, productName, currentNote) {
    document.getElementById('note-product-id').value = productId;
    document.getElementById('note-product-name').innerText = productName;
    document.getElementById('note-input').value = currentNote;

    const myModal = new bootstrap.Modal(document.getElementById('noteModal'));
    myModal.show();
}

function saveNote() {
    if (!currentDeskId) return;

    const productId = document.getElementById('note-product-id').value;
    const noteText = document.getElementById('note-input').value;

    fetch('/api/update-note', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            desk_id: currentDeskId,
            product_id: productId,
            note: noteText
        })
    })
    .then(r => r.json())
    .then(d => {
        if (d.success) {
            location.reload();
        } else {
            alert("Không thể lưu ghi chú (Chỉ sửa được món chưa gửi bếp!)");
        }
    });
}

function toggleSidebar() {
    const s = document.getElementById('mainSidebar');
    const b = document.querySelector('.sidebar-backdrop');
    if (s.classList.contains('show')) {
        s.classList.remove('show'); b.classList.remove('show');
    } else {
        s.classList.add('show'); b.classList.add('show');
    }
}

function sendPaymentRequest() {
    if (!currentDeskId) return alert("Vui lòng chọn bàn trước!");

    if(!confirm("Gửi yêu cầu thanh toán cho bàn này tới Thu ngân?")) return;

    fetch('/api/request-payment', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ desk_id: currentDeskId })
    })
    .then(r => r.json())
    .then(d => {
        alert(d.message);
    })
    .catch(err => alert("Lỗi kết nối!"));
}

const deskModal = new bootstrap.Modal(document.getElementById('deskActionModal'));

function openDeskModal() {
    if (!currentDeskId) return;
    document.getElementById('modal-desk-name').innerText = `Bàn ${currentDeskId}`;
    deskModal.show();
}

function confirmSwitch() {
    const targetId = document.getElementById('select-switch-target').value;
    if (!targetId) return alert("Vui lòng chọn bàn đích!");

    if(!confirm("Bạn chắc chắn muốn CHUYỂN sang bàn này?")) return;

    fetch('/api/desk/switch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ current_id: currentDeskId, target_id: targetId })
    })
    .then(r => r.json())
    .then(d => {
        alert(d.message);
        if(d.success) window.location.href = `/?desk_id=${targetId}`;
    });
}

function confirmMerge() {
    const targetId = document.getElementById('select-merge-target').value;
    if (!targetId) return alert("Vui lòng chọn bàn đích!");

    if(!confirm("CẢNH BÁO: Gộp bàn xong không thể tách ra lại. Tiếp tục?")) return;

    fetch('/api/desk/merge', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ source_id: currentDeskId, target_id: targetId })
    })
    .then(r => r.json())
    .then(d => {
        alert(d.message);
        if(d.success) window.location.href = `/?desk_id=${targetId}`;
    });
}