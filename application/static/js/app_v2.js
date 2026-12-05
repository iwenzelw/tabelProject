document.addEventListener('DOMContentLoaded', () => {
    // 1. Auto-dismiss flash alerts
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            setTimeout(() => alert.remove(), 500);
        }, 4000);
    });

    // 2. Tabel interactive grid logic
    const tabelTable = document.getElementById('tabelTable');
    if (tabelTable) {
        const inputs = tabelTable.querySelectorAll('.cell-input');
        const btnFill = document.getElementById('btnFill');
        const btnClear = document.getElementById('btnClear');
        const btnSave = document.getElementById('btnSave');

        // Helper to format money
        function formatMoney(num) {
            return Math.round(num).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + ' ₽';
        }

        // Update cell highlight class based on value
        function updateCellHighlight(input) {
            const td = input.closest('td');
            if (!td) return;
            const val = input.value.trim().toUpperCase();

            td.classList.remove('status-ot', 'status-b');
            if (val === 'ОТ') td.classList.add('status-ot');
            if (val === 'Б') td.classList.add('status-b');
        }

        // Recalculate single row
        function recalcRow(row) {
            if (!row) return;
            let days = 0;
            let hours = 0;

            const rowInputs = row.querySelectorAll('.cell-input');
            rowInputs.forEach(inp => {
                const raw = inp.value.trim().toUpperCase();
                if (!raw) return;

                if (raw.includes('/')) {
                    const parts = raw.split('/');
                    let h = 0;
                    parts.forEach(p => {
                        const num = parseFloat(p.replace(',', '.'));
                        if (!isNaN(num)) h += num;
                    });
                    if (h > 0) {
                        days += 1;
                        hours += h;
                    }
                } else {
                    const num = parseFloat(raw.replace(',', '.'));
                    if (!isNaN(num) && num > 0) {
                        days += 1;
                        hours += num;
                    }
                }
            });

            // Update DOM totals for row
            const rowDaysEl = row.querySelector('.row-days');
            const rowHoursEl = row.querySelector('.row-hours');
            if (rowDaysEl) rowDaysEl.textContent = days;
            if (rowHoursEl) rowHoursEl.textContent = Number.isInteger(hours) ? hours : hours.toFixed(1);

            // Calculate pay
            const paymentType = row.dataset.paymentType;
            const rate = parseFloat(row.dataset.rate) || 0;
            const normDays = parseFloat(row.dataset.normDays) || 21;

            let pay = 0;
            if (paymentType === 'monthly') {
                pay = normDays > 0 ? (rate / normDays) * days : 0;
            } else if (paymentType === 'hourly') {
                pay = rate * hours;
            } else if (paymentType === 'daily') {
                pay = rate * days;
            }

            const payEl = row.querySelector('.row-pay');
            if (payEl) {
                payEl.textContent = formatMoney(pay);
                payEl.dataset.rawPay = pay;
            }

            recalcGrandTotals();
        }

        // Recalculate footer grand totals
        function recalcGrandTotals() {
            let totalDays = 0;
            let totalHours = 0;
            let totalPay = 0;

            const rows = tabelTable.querySelectorAll('tbody tr[data-emp-id]');
            rows.forEach(row => {
                totalDays += parseInt(row.querySelector('.row-days')?.textContent, 10) || 0;
                totalHours += parseFloat(row.querySelector('.row-hours')?.textContent) || 0;
                totalPay += parseFloat(row.querySelector('.row-pay')?.dataset.rawPay) || 0;
            });

            const tdDays = document.getElementById('totalDays');
            const tdHours = document.getElementById('totalHours');
            const tdPay = document.getElementById('totalPay');

            if (tdDays) tdDays.textContent = totalDays;
            if (tdHours) tdHours.textContent = Number.isInteger(totalHours) ? totalHours : totalHours.toFixed(1);
            if (tdPay) tdPay.textContent = formatMoney(totalPay);
        }

        // Input event listeners
        inputs.forEach(input => {
            // Sync initial highlight on load
            updateCellHighlight(input);

            input.addEventListener('input', function () {
                updateCellHighlight(this);
                recalcRow(this.closest('tr'));
            });

            input.addEventListener('blur', function () {
    const val = this.value.trim();
    if (val === '0') {
        this.value = '';
    } else if (val !== '') {
        this.value = val.toUpperCase();
    }
    const td = this.closest('td');
    const upper = this.value.trim().toUpperCase();
    td.classList.remove('status-vacation', 'status-sick');
    if (upper === 'ОТ') td.classList.add('status-vacation');
    if (upper === 'Б') td.classList.add('status-sick');
    recalcRow(this.closest('tr'));
});


            // Arrow navigation & Enter across employee rows
            input.addEventListener('keydown', function (e) {
                const tr = this.closest('tr[data-emp-id]');
                if (!tr) return;

                const rowInputs = Array.from(tr.querySelectorAll('.cell-input'));
                const colIndex = rowInputs.indexOf(this);
                const allEmpRows = Array.from(tabelTable.querySelectorAll('tbody tr[data-emp-id]'));
                const rowIndex = allEmpRows.indexOf(tr);

                if (e.key === 'ArrowRight') {
                    if (colIndex < rowInputs.length - 1) {
                        rowInputs[colIndex + 1].focus();
                        rowInputs[colIndex + 1].select();
                    }
                } else if (e.key === 'ArrowLeft') {
                    if (colIndex > 0) {
                        rowInputs[colIndex - 1].focus();
                        rowInputs[colIndex - 1].select();
                    }
                } else if (e.key === 'ArrowDown' || e.key === 'Enter') {
                    e.preventDefault();
                    const nextTr = allEmpRows[rowIndex + 1];
                    if (nextTr) {
                        const nextInputs = nextTr.querySelectorAll('.cell-input');
                        if (nextInputs[colIndex]) {
                            nextInputs[colIndex].focus();
                            nextInputs[colIndex].select();
                        }
                    }
                } else if (e.key === 'ArrowUp') {
                    e.preventDefault();
                    const prevTr = allEmpRows[rowIndex - 1];
                    if (prevTr) {
                        const prevInputs = prevTr.querySelectorAll('.cell-input');
                        if (prevInputs[colIndex]) {
                            prevInputs[colIndex].focus();
                            prevInputs[colIndex].select();
                        }
                    }
                }
            });
        });

        // Fill working days with "8"
        if (btnFill) {
            btnFill.addEventListener('click', () => {
                const rows = tabelTable.querySelectorAll('tbody tr[data-emp-id]');
                rows.forEach(row => {
                    const rowInputs = row.querySelectorAll('.cell-input');
                    rowInputs.forEach(inp => {
                        if (inp.dataset.isWeekend === '0' && inp.value.trim() === '') {
                            inp.value = '8';
                            updateCellHighlight(inp);
                        }
                    });
                    recalcRow(row);
                });
            });
        }

        // Clear all cells
        if (btnClear) {
            btnClear.addEventListener('click', () => {
                if (!confirm('Очистить все ячейки в текущем табеле?')) return;
                const rows = tabelTable.querySelectorAll('tbody tr[data-emp-id]');
                rows.forEach(row => {
                    const rowInputs = row.querySelectorAll('.cell-input');
                    rowInputs.forEach(inp => {
                        inp.value = '';
                        updateCellHighlight(inp);
                    });
                    recalcRow(row);
                });
            });
        }

        // Save via AJAX
        if (btnSave) {
            btnSave.addEventListener('click', async () => {
                if (!window.TABEL_CONFIG || !window.TABEL_CONFIG.saveUrl) {
                    showToast('Конфигурация сохранения не найдена', 'error');
                    return;
                }

                const originalText = btnSave.innerHTML;
                btnSave.disabled = true;
                btnSave.innerHTML = 'Сохранение...';

                const data = {};
                const rows = tabelTable.querySelectorAll('tbody tr[data-emp-id]');
                rows.forEach(row => {
                    const empId = row.dataset.empId;
                    data[empId] = {};
                    row.querySelectorAll('.cell-input').forEach(inp => {
                        const day = inp.dataset.day;
                        const normalizedVal = inp.value.trim().toUpperCase();
                        inp.value = normalizedVal;
                        updateCellHighlight(inp);
                        data[empId][day] = normalizedVal;
                    });
                });

                try {
                    const response = await fetch(window.TABEL_CONFIG.saveUrl, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': window.TABEL_CONFIG.csrfToken
                        },
                        body: JSON.stringify({
                            year: window.TABEL_CONFIG.year,
                            month: window.TABEL_CONFIG.month,
                            records: data
                        })
                    });

                    const result = await response.json();
                    if (result.status === 'ok') {
                        showToast('Табель успешно сохранён!', 'success');
                    } else {
                        showToast('Ошибка при сохранении: ' + (result.message || 'неизвестная ошибка'), 'error');
                    }
                } catch (err) {
                    showToast('Ошибка сети при сохранении табеля', 'error');
                } finally {
                    btnSave.disabled = false;
                    btnSave.innerHTML = originalText;
                }
            });
        }

        // Toast helper
        function showToast(message, type) {
            const existing = document.querySelector('.toast-notification');
            if (existing) existing.remove();

            const toast = document.createElement('div');
            toast.className = `toast-notification toast-${type}`;
            toast.textContent = message;
            Object.assign(toast.style, {
                position: 'fixed',
                bottom: '24px',
                right: '24px',
                padding: '12px 20px',
                borderRadius: '8px',
                color: '#fff',
                fontWeight: '500',
                fontSize: '0.9rem',
                zIndex: '9999',
                boxShadow: '0 10px 15px -3px rgba(0,0,0,0.15)',
                background: type === 'success' ? '#10b981' : '#ef4444',
                transition: 'opacity 0.3s ease'
            });

            document.body.appendChild(toast);
            setTimeout(() => {
                toast.style.opacity = '0';
                setTimeout(() => toast.remove(), 300);
            }, 3000);
        }
    }

    // 3. Employee Modal Logic
    const empModal = document.getElementById('empModal');
    const btnAddEmp = document.getElementById('btnAddEmp');
    const btnCloseModal = document.getElementById('btnCloseModal');
    const btnCancelModal = document.getElementById('btnCancelModal');
    const empForm = document.getElementById('empForm');
    const modalTitle = document.getElementById('modalTitle');

    if (empModal) {
        function openModal() {
            empModal.classList.add('active');
        }

        function closeModal() {
            empModal.classList.remove('active');
        }

        if (btnAddEmp) {
            btnAddEmp.addEventListener('click', () => {
                modalTitle.textContent = 'Добавить сотрудника';
                if (window.EMP_URLS?.create) {
                    empForm.action = window.EMP_URLS.create;
                }
                empForm.reset();
                const statusGroup = document.getElementById('empStatusGroup');
                if (statusGroup) statusGroup.style.display = 'none';
                openModal();
            });
        }

        if (btnCloseModal) btnCloseModal.addEventListener('click', closeModal);
        if (btnCancelModal) btnCancelModal.addEventListener('click', closeModal);

        empModal.addEventListener('click', (e) => {
            if (e.target === empModal) closeModal();
        });

        // Edit buttons
        const editBtns = document.querySelectorAll('.btn-edit-emp');
        editBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                modalTitle.textContent = 'Редактировать сотрудника';
                empForm.action = btn.dataset.editUrl;

                document.getElementById('fieldName').value = btn.dataset.name || '';
                document.getElementById('fieldTab').value = btn.dataset.tab || '';
                document.getElementById('fieldPosition').value = btn.dataset.position || '';
                document.getElementById('fieldDept').value = btn.dataset.dept || '';
                document.getElementById('fieldPayType').value = btn.dataset.payType || '';
                document.getElementById('fieldRate').value = btn.dataset.rate || '';
                document.getElementById('fieldStatus').value = btn.dataset.status || '';

                const statusGroup = document.getElementById('empStatusGroup');
                if (statusGroup) statusGroup.style.display = 'block';
                openModal();
            });
        });
    }
});
