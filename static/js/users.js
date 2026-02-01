function submitAddUser() {
    const name = document.getElementById('new-name').value;
    const username = document.getElementById('new-username').value;
    const password = document.getElementById('new-password').value;
    const role = document.getElementById('new-role').value;
    const avatarFile = document.getElementById('new-avatar').files[0];

    if(!name || !username || !password) {
        alert("Vui lòng nhập đầy đủ thông tin!"); return;
    }

    const btn = document.getElementById('btn-save');
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i> Đang xử lý...';

    const formData = new FormData();
    formData.append('name', name);
    formData.append('username', username);
    formData.append('password', password);
    formData.append('role', role);
    if (avatarFile) {
        formData.append('avatar', avatarFile);
    }

    fetch('/api/admin/users/add', {
        method: 'POST',
        body: formData
    })
    .then(r => r.json())
    .then(data => {
        if(data.success) {
            alert("Thêm nhân viên thành công!");
            location.reload();
        } else {
            alert("Lỗi: " + data.message);
            btn.disabled = false;
            btn.innerHTML = '<i class="fas fa-save me-2"></i> Lưu lại';
        }
    })
    .catch(err => {
        console.error(err);
        alert("Có lỗi xảy ra khi kết nối server");
        btn.disabled = false;
        btn.innerHTML = '<i class="fas fa-save me-2"></i> Lưu lại';
    });
}

function deleteUser(id, name) {
    if(confirm("Bạn có chắc muốn XÓA nhân viên: " + name + " không?\nHành động này không thể hoàn tác!")) {
        fetch('/api/admin/users/delete/' + id, { method: 'POST' })
        .then(r => r.json())
        .then(data => {
            if(data.success) {
                location.reload();
            } else {
                alert("Lỗi: " + data.message);
            }
        });
    }
}