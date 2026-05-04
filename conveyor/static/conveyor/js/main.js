/**
 * Кредитный Конвейер — Клиентский JavaScript
 * Inline-валидация, маски ввода, AJAX-пересчёт, toggle супруга
 */

document.addEventListener('DOMContentLoaded', function () {

    // ── СНИЛС: inline-валидация ──
    const snilsInput = document.getElementById('id_snils');
    if (snilsInput) {
        snilsInput.addEventListener('input', function () {
            formatSnils(this);
        });
        snilsInput.addEventListener('blur', function () {
            validateSnilsField(this);
        });
    }

    // ── ИНН: inline-валидация ──
    const innInput = document.getElementById('id_inn');
    if (innInput) {
        innInput.addEventListener('blur', function () {
            validateInnField(this);
        });
    }

    // ── Toggle поля дохода супруга ──
    const spouseCheckbox = document.getElementById('id_has_spouse');
    const spouseFields = document.querySelector('.spouse-fields');
    if (spouseCheckbox && spouseFields) {
        function toggleSpouse() {
            if (spouseCheckbox.checked) {
                spouseFields.classList.remove('hidden');
                spouseFields.classList.add('visible');
            } else {
                spouseFields.classList.remove('visible');
                spouseFields.classList.add('hidden');
                const spouseIncome = document.getElementById('id_spouse_income');
                if (spouseIncome) spouseIncome.value = '0';
            }
        }
        toggleSpouse();
        spouseCheckbox.addEventListener('change', toggleSpouse);
    }

    // ── AJAX пересчёт графика (на странице детали) ──
    const rateInput = document.getElementById('id_new_rate');
    if (rateInput) {
        let debounceTimer;
        rateInput.addEventListener('input', function () {
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(() => recalculateSchedule(), 500);
        });
    }
});


// === СНИЛС: форматирование ===
function formatSnils(input) {
    let val = input.value.replace(/\D/g, '');
    if (val.length > 11) val = val.substring(0, 11);

    let formatted = '';
    for (let i = 0; i < val.length; i++) {
        if (i === 3 || i === 6) formatted += '-';
        if (i === 9) formatted += ' ';
        formatted += val[i];
    }
    input.value = formatted;
}


// === СНИЛС: проверка контрольного числа ===
function validateSnilsField(input) {
    const digits = input.value.replace(/\D/g, '');
    clearFieldError(input);

    if (digits.length === 0) return;

    if (digits.length !== 11) {
        setFieldError(input, 'СНИЛС должен содержать 11 цифр');
        return;
    }

    // Контрольное число
    let sum = 0;
    for (let i = 0; i < 9; i++) {
        sum += parseInt(digits[i]) * (9 - i);
    }

    let expected;
    if (sum < 100) {
        expected = sum;
    } else if (sum === 100 || sum === 101) {
        expected = 0;
    } else {
        const remainder = sum % 101;
        expected = remainder < 100 ? remainder : 0;
    }

    const checkDigits = parseInt(digits.substring(9, 11));
    if (checkDigits !== expected) {
        setFieldError(input, 'Проверьте правильность ввода СНИЛС');
    }
}


// === ИНН: проверка контрольного числа ===
function validateInnField(input) {
    const digits = input.value.replace(/\D/g, '');
    clearFieldError(input);

    if (digits.length === 0) return;

    if (digits.length !== 12) {
        setFieldError(input, 'ИНН физического лица должен содержать 12 цифр');
        return;
    }

    const d = digits.split('').map(Number);

    // 11-я цифра
    const w11 = [7, 2, 4, 10, 3, 5, 9, 4, 6, 8];
    let n1 = 0;
    for (let i = 0; i < 10; i++) n1 += d[i] * w11[i];
    n1 = n1 % 11;
    if (n1 > 9) n1 = 0;

    // 12-я цифра
    const w12 = [3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8];
    let n2 = 0;
    for (let i = 0; i < 11; i++) n2 += d[i] * w12[i];
    n2 = n2 % 11;
    if (n2 > 9) n2 = 0;

    if (d[10] !== n1 || d[11] !== n2) {
        setFieldError(input, 'Проверьте правильность ввода ИНН');
    }
}


// === Подсветка ошибок ===
function setFieldError(input, message) {
    input.classList.add('is-invalid');
    // Удаляем предыдущее сообщение
    const existing = input.parentNode.querySelector('.error-message');
    if (existing) existing.remove();

    const div = document.createElement('div');
    div.className = 'error-message';
    div.textContent = message;
    input.parentNode.appendChild(div);
}

function clearFieldError(input) {
    input.classList.remove('is-invalid');
    const msg = input.parentNode.querySelector('.error-message');
    if (msg) msg.remove();
}


// === AJAX: пересчёт графика платежей ===
function recalculateSchedule() {
    const appId = document.getElementById('app-id');
    if (!appId) return;

    const params = new URLSearchParams({
        amount: document.getElementById('app-amount')?.dataset.value || '0',
        rate: document.getElementById('id_new_rate')?.value || '0',
        term: document.getElementById('app-term')?.dataset.value || '0',
        income: document.getElementById('app-income')?.dataset.value || '0',
        spouse_income: document.getElementById('app-spouse-income')?.dataset.value || '0',
        existing: document.getElementById('app-existing')?.dataset.value || '0',
        has_spouse: document.getElementById('app-has-spouse')?.dataset.value || 'false',
    });

    fetch(`/api/recalculate/?${params}`)
        .then(r => r.json())
        .then(data => {
            if (data.error) return;

            // Обновляем платёж
            const paymentEl = document.getElementById('preview-payment');
            if (paymentEl) paymentEl.textContent = parseFloat(data.monthly_payment).toLocaleString('ru-RU', { minimumFractionDigits: 2 }) + ' ₽';

            // Обновляем ПДН
            const pdnEl = document.getElementById('preview-pdn');
            if (pdnEl) {
                const pdn = parseFloat(data.pdn);
                pdnEl.textContent = pdn.toFixed(2) + '%';

                // Цвет
                pdnEl.className = 'stat-value';
                if (pdn < 30) pdnEl.style.color = 'var(--green)';
                else if (pdn <= 50) pdnEl.style.color = 'var(--yellow)';
                else pdnEl.style.color = 'var(--red)';
            }

            // Обновляем таблицу графика
            const tbody = document.getElementById('schedule-tbody');
            if (tbody && data.schedule) {
                tbody.innerHTML = '';
                data.schedule.forEach(row => {
                    const tr = document.createElement('tr');
                    tr.innerHTML = `
                        <td>${row.month}</td>
                        <td>${parseFloat(row.payment).toLocaleString('ru-RU', {minimumFractionDigits: 2})}</td>
                        <td>${parseFloat(row.interest).toLocaleString('ru-RU', {minimumFractionDigits: 2})}</td>
                        <td>${parseFloat(row.principal).toLocaleString('ru-RU', {minimumFractionDigits: 2})}</td>
                        <td>${parseFloat(row.balance).toLocaleString('ru-RU', {minimumFractionDigits: 2})}</td>
                    `;
                    tbody.appendChild(tr);
                });
            }
        })
        .catch(err => console.error('Ошибка пересчёта:', err));
}
