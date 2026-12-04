function openEmployeeModal(mode = 'add') {
    const modal = document.getElementById('employeeModal');
    const title = document.getElementById('modalTitle');
    const form = document.getElementById('employeeForm');

    if (!modal) return;

    if (mode === 'add') {
        if (title) title.textContent = 'Новый сотрудник';
        if (form) {
            form.reset();
            if (form.elements['employee_id']) form.elements['employee_id'].value = '';
        }
    }

    modal.classList.add('active');
    modal.style.display = 'flex';
}

function openEditEmployee(btn) {
    const modal = document.getElementById('employeeModal');
    const title = document.getElementById('modalTitle');
    const form = document.getElementById('employeeForm');

    if (!modal || !form) return;

    if (title) title.textContent = 'Редактировать карточку сотрудника';

    form.elements['employee_id'].value = btn.dataset.id || '';
    form.elements['full_name'].value = btn.dataset.name || '';
    form.elements['tabel_number'].value = btn.dataset.tabel || '';
    form.elements['position'].value = btn.dataset.position || '';
    form.elements['department'].value = btn.dataset.department || 'it';
    form.elements['payment_type'].value = btn.dataset.paymentType || 'salary';
    form.elements['rate_amount'].value = (btn.dataset.rateAmount || '0').replace(',', '.');
    form.elements['status'].value = btn.dataset.status || 'active';
    form.elements['phone'].value = btn.dataset.phone || '';
    form.elements['email'].value = btn.dataset.email || '';

    modal.classList.add('active');
    modal.style.display = 'flex';
}

function closeEmployeeModal() {
    const modal = document.getElementById('employeeModal');
    if (!modal) return;
    modal.classList.remove('active');
    modal.style.display = 'none';
}

function recalculateRow(row) {
    const inputs = row.querySelectorAll('.day-input');
    let totalDays = 0;
    let totalHours = 0;

    inputs.forEach(input => {
        const td = input.closest('td');
        const val = input.value.trim().toUpperCase().replace(',', '.');

        if (td && !td.classList.contains('weekend')) {
            td.classList.remove('status-vacation', 'status-sick');
            if (val === 'ОТ') td.classList.add('status-vacation');
            if (val === 'Б') td.classList.add('status-sick');
        }

        const num = parseFloat(val);
        if (!isNaN(num) && num > 0) {
            totalDays += 1;
            totalHours += num;
        }
    });

    const daysCell = row.querySelector('.total-days');
    const hoursCell = row.querySelector('.total-hours');
    const payCell = row.querySelector('.total-pay');

    if (daysCell) daysCell.textContent = totalDays;
    if (hoursCell) hoursCell.textContent = Number.isInteger(totalHours) ? totalHours : totalHours.toFixed(1);

    if (payCell) {
        const payType = row.dataset.paymentType || 'salary';
        const rateAmount = parseFloat((row.dataset.rateAmount || '0').replace(',', '.')) || 0;
        const normDays = parseFloat(row.dataset.normDays || '22') || 22;

        let totalPay = 0;
        if (payType === 'salary') {
            totalPay = (rateAmount / normDays) * totalDays;
        } else if (payType === 'hourly') {
            totalPay = rateAmount * totalHours;
        } else if (payType === 'daily') {
            totalPay = rateAmount * totalDays;
        }

        payCell.textContent = Math.round(totalPay).toLocaleString('ru-RU') + ' ₽';
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const modal = document.getElementById('employeeModal');
    if (modal) {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) closeEmployeeModal();
        });
    }

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') closeEmployeeModal();
    });

    const dayInputs = document.querySelectorAll('.day-input');
    dayInputs.forEach(input => {
        input.addEventListener('input', () => {
            const row = input.closest('tr');
            if (row) recalculateRow(row);
        });
    });

    const searchInput = document.getElementById('searchInput');
    const deptFilter = document.getElementById('deptFilter');
    const statusFilter = document.getElementById('statusFilter');
    const empTable = document.getElementById('employeesTable');

    if (searchInput && empTable) {
        const filterEmployees = () => {
            const query = searchInput.value.toLowerCase().trim();
            const dept = deptFilter ? deptFilter.value : 'all';
            const status = statusFilter ? statusFilter.value : 'all';
            const rows = empTable.querySelectorAll('tbody tr[data-dept]');

            rows.forEach(row => {
                const text = row.textContent.toLowerCase();
                const rowDept = row.getAttribute('data-dept');
                const rowStatus = row.getAttribute('data-status');

                const matchesSearch = text.includes(query);
                const matchesDept = dept === 'all' || rowDept === dept;
                const matchesStatus = status === 'all' || rowStatus === status;

                row.style.display = (matchesSearch && matchesDept && matchesStatus) ? '' : 'none';
            });
        };

        searchInput.addEventListener('input', filterEmployees);
        if (deptFilter) deptFilter.addEventListener('change', filterEmployees);
        if (statusFilter) statusFilter.addEventListener('change', filterEmployees);
    }
});
