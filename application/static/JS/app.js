function openEmployeeModal(mode = 'add', data = null) {
    const modal = document.getElementById('employeeModal');
    const title = document.getElementById('modalTitle');
    const form = document.getElementById('employeeForm');

    if (!modal) {
        console.error('Элемент id="employeeModal" не найден на странице.');
        return;
    }

    if (mode === 'edit' && data) {
        if (title) title.textContent = 'Редактировать карточку сотрудника';
        if (form) {
            if (form.elements['employee_id']) form.elements['employee_id'].value = data.id || '';
            if (form.elements['full_name']) form.elements['full_name'].value = data.name || '';
            if (form.elements['tabel_number']) form.elements['tabel_number'].value = data.tabel || '';
            if (form.elements['position']) form.elements['position'].value = data.position || '';
            if (form.elements['department']) form.elements['department'].value = data.department || '';
            if (form.elements['rate']) form.elements['rate'].value = data.rate || '1.0';
            if (form.elements['status']) form.elements['status'].value = data.status || 'active';
        }
    } else {
        if (title) title.textContent = 'Новый сотрудник';
        if (form) {
            form.reset();
            if (form.elements['employee_id']) form.elements['employee_id'].value = '';
        }
    }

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
        const val = input.value.trim().toUpperCase();
        const cell = input.closest('.day-cell');

        if (cell && !cell.classList.contains('weekend')) {
            cell.classList.remove('status-vacation', 'status-sick');
            if (val === 'ОТ') {
                cell.classList.add('status-vacation');
            } else if (val === 'Б') {
                cell.classList.add('status-sick');
            }
        }

        const num = parseFloat(val.replace(',', '.'));
        if (!isNaN(num) && num > 0) {
            totalDays += 1;
            totalHours += num;
        }
    });

    const daysCell = row.querySelector('.total-days');
    const hoursCell = row.querySelector('.total-hours');
    if (daysCell) daysCell.textContent = totalDays;
    if (hoursCell) hoursCell.textContent = Number.isInteger(totalHours) ? totalHours : totalHours.toFixed(1);
}

function filterEmployees() {
    const searchInput = document.getElementById('employeeSearch');
    const deptSelect = document.getElementById('deptFilter');
    const statusSelect = document.getElementById('statusFilter');
    const rows = document.querySelectorAll('#employeesTable tbody tr[data-name]');

    if (!rows.length) return;

    const query = searchInput ? searchInput.value.toLowerCase().trim() : '';
    const dept = deptSelect ? deptSelect.value : 'all';
    const status = statusSelect ? statusSelect.value : 'all';

    rows.forEach(row => {
        const name = (row.dataset.name || '').toLowerCase();
        const tabel = (row.dataset.tabel || '').toLowerCase();
        const rowDept = row.dataset.department || '';
        const rowStatus = row.dataset.status || '';

        const matchesQuery = !query || name.includes(query) || tabel.includes(query);
        const matchesDept = dept === 'all' || rowDept === dept;
        const matchesStatus = status === 'all' || rowStatus === status;

        row.style.display = (matchesQuery && matchesDept && matchesStatus) ? '' : 'none';
    });
}

document.addEventListener('DOMContentLoaded', () => {
    const modal = document.getElementById('employeeModal');
    if (modal) {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                closeEmployeeModal();
            }
        });
    }

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeEmployeeModal();
        }
    });

    const tabelInputs = document.querySelectorAll('.day-input');
    tabelInputs.forEach(input => {
        input.addEventListener('input', () => {
            const row = input.closest('tr');
            if (row) recalculateRow(row);
        });
    });

    const searchInput = document.getElementById('employeeSearch');
    const deptSelect = document.getElementById('deptFilter');
    const statusSelect = document.getElementById('statusFilter');

    if (searchInput) searchInput.addEventListener('input', filterEmployees);
    if (deptSelect) deptSelect.addEventListener('change', filterEmployees);
    if (statusSelect) statusSelect.addEventListener('change', filterEmployees);
});
