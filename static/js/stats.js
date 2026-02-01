    document.getElementById('today-date').innerText = new Date().toLocaleDateString('vi-VN');

    const dateInput = document.getElementById('dateInput');
    const monthInput = document.querySelector('input[name="month"]');
    const yearInput = document.querySelector('input[name="year"]');

    dateInput.addEventListener('change', function() {
        if(this.value) {
            monthInput.value = ''; yearInput.value = '';
            monthInput.disabled = true; yearInput.disabled = true;
        } else {
            monthInput.disabled = false; yearInput.disabled = false;
        }
    });

    monthInput.addEventListener('input', function() {
        if(this.value) {
            dateInput.value = '';
            dateInput.disabled = true;
        } else {
            if(!yearInput.value) dateInput.disabled = false;
        }
    });


    let labels = [];
    let data = [];

    {% if stats %}
        {% for s in stats %}
            labels.push('{{ s[0] }}');
            data.push({{ s[1] }});
        {% endfor %}
    {% endif %}

    if (labels.length > 0) {
        const ctx = document.getElementById('revenueChart').getContext('2d');
        new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: labels,
                datasets: [{
                    data: data,
                    backgroundColor: [
                        '#6610f2',
                        '#20c997',
                        '#fd7e14',
                        '#0d6efd',
                        '#ffc107',
                        '#dc3545',
                        '#6c757d'
                    ],
                    borderWidth: 0,
                    hoverOffset: 10
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: { padding: 20, usePointStyle: true }
                    }
                },
                cutout: '65%'
            }
        });
    }