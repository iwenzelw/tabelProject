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

function updateDayCellStyle(input) {
    const td = input.closest('td');
    if (!td) return;
    const val = input.value.trim().toUpperCase();

    if (!td.classList.contains('weekend') && !td.classList.contains('holiday')) {
        td.classList.remove('status-vacation', 'status-sick');
        if (val === 'ОТ') td.classList.add('status-vacation');
        if (val === 'Б') td.classList.add('status-sick');
    }
}

function recalculateRow(row) {
    const inputs = row.querySelectorAll('.day-input');
    let totalDays = 0;
    let totalHours = 0;

    inputs.forEach(input => {
        updateDayCellStyle(input);
        const val = input.value.trim().toUpperCase().replace(',', '.');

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

        const formattedPay = Math.round(totalPay).toLocaleString('ru-RU') + ' ₽';
        const link = payCell.querySelector('a');
        if (link) {
            link.textContent = formattedPay;
        } else {
            payCell.textContent = formattedPay;
        }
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
        updateDayCellStyle(input);

        input.addEventListener('input', () => {
            const row = input.closest('tr');
            if (row) recalculateRow(row);
        });

        input.addEventListener('blur', () => {
            const val = input.value.trim();
            if (val === '0') {
                input.value = '';
            } else if (val !== '') {
                input.value = val.toUpperCase();
            }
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

function fillBySchedule() {
    const rows = document.querySelectorAll('#tabel-form tbody tr[data-payment-type]');
    if (!rows.length) return;

    let filledCells = 0;

    rows.forEach(row => {
        const empStatus = row.dataset.status || 'active';
        const inputs = row.querySelectorAll('.day-input');

        inputs.forEach(input => {
            if (input.value.trim() === '') {
                const td = input.closest('td');
                const isNonWorking = td && (td.classList.contains('weekend') || td.classList.contains('holiday'));

                if (isNonWorking) {
                    input.value = 'В';
                } else if (empStatus === 'vacation') {
                    input.value = 'ОТ';
                } else if (empStatus === 'sick') {
                    input.value = 'Б';
                } else {
                    input.value = '8';
                }
                filledCells++;
            }
        });

        recalculateRow(row);
    });

    if (filledCells === 0) {
        alert('Все ячейки в текущем табеле уже заполнены.');
    }
}

function clearTabel() {
    const rows = document.querySelectorAll('#tabel-form tbody tr[data-payment-type]');
    if (!rows.length) return;

    if (!confirm('Очистить все ячейки в текущем табеле? (Для окончательного удаления из базы нажмите «Сохранить табель» после очистки).')) {
        return;
    }

    rows.forEach(row => {
        const inputs = row.querySelectorAll('.day-input');
        inputs.forEach(input => {
            input.value = '';
        });
        recalculateRow(row);
    });
}

let tabelSortAsc = true;

function sortEmployeesByTabel() {
    const table = document.getElementById('employeesTable');
    const icon = document.getElementById('tabelSortIcon');
    if (!table) return;

    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr[data-dept]'));
    if (!rows.length) return;

    tabelSortAsc = !tabelSortAsc;
    if (icon) icon.textContent = tabelSortAsc ? '↑' : '↓';

    rows.sort((a, b) => {
        const valA = a.cells[0].textContent.trim();
        const valB = b.cells[0].textContent.trim();
        return tabelSortAsc
            ? valA.localeCompare(valB, undefined, { numeric: true })
            : valB.localeCompare(valA, undefined, { numeric: true });
    });

    rows.forEach(row => tbody.appendChild(row));
}
