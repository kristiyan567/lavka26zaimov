
const products = [
    { name: "Минерална вода", price: 1.50, emoji: "💧" },
    { name: "Кока-Кола", price: 2.50, emoji: "🥤" },
    { name: "Фанта", price: 2.50, emoji: "🧃" },
    { name: "Студен чай", price: 2.80, emoji: "🧋" },
    { name: "Чипс", price: 2.00, emoji: "🍟" },
    { name: "Шоколад Milka", price: 3.50, emoji: "🍫" },
    { name: "Бисквити", price: 1.80, emoji: "🍪" },
    { name: "Кроасан", price: 2.20, emoji: "🥐" },
    { name: "Сандвич", price: 4.50, emoji: "🥪" },
    { name: "Хот-дог", price: 3.50, emoji: "🌭" },
    { name: "Дъвки", price: 1.20, emoji: "🍬" },
    { name: "Бонбони", price: 2.50, emoji: "🍭" },
    { name: "Ябълка", price: 1.00, emoji: "🍎" },
    { name: "Банан", price: 1.20, emoji: "🍌" },
    { name: "Поничка", price: 2.80, emoji: "🍩" },
    { name: "Кафе", price: 2.00, emoji: "☕" },
    { name: "Пица", price: 5.50, emoji: "🍕" },
    { name: "Сладолед", price: 3.00, emoji: "🍦" },
    { name: "Портокал", price: 1.50, emoji: "🍊" },
    { name: "Донът", price: 3.00, emoji: "🍩" }
];

let cart = [];

// ПОКАЗВАНЕ НА ПРОДУКТИТЕ
function showProducts() {
    const list = document.getElementById("productList");

    list.innerHTML = products.map((product, index) => `
        <div class="product">
            <div class="product-image">${product.emoji}</div>
            <h3>${product.name}</h3>
            <p class="price">
                ${product.price.toFixed(2)} лв.
            </p>
            <button onclick="addToCart(${index})">
                🛒 Добави
            </button>
        </div>
    `).join("");
}

// ДОБАВЯНЕ В КОЛИЧКАТА
function addToCart(index) {
    if (!products[index]) return;

    cart.push(products[index]);
    showCart();
}

// ПОКАЗВАНЕ НА КОЛИЧКАТА
function showCart() {
    const items = document.getElementById("cartItems");
    const totalElement = document.getElementById("total");

    let total = 0;

    if (cart.length === 0) {
        items.textContent = "Количката е празна.";
    } else {
        items.innerHTML = cart.map((product, index) => {
            total += product.price;

            return `
                <div class="cart-item">
                    <span>
                        ${product.emoji} ${product.name}
                        - ${product.price.toFixed(2)} лв.
                    </span>

                    <button onclick="removeItem(${index})">
                        ❌ Премахни
                    </button>
                </div>
            `;
        }).join("");
    }

    totalElement.textContent = total.toFixed(2);
}

// ПРЕМАХВАНЕ НА ПРОДУКТ
function removeItem(index) {
    cart.splice(index, 1);
    showCart();
}

// ЗАЩИТА НА ТЕКСТА В БЕЛЕЖКАТА
function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}

// ЗАВЪРШВАНЕ НА ПОРЪЧКАТА
function checkout() {
    if (cart.length === 0) {
        alert("Количката е празна!");
        return;
    }

    const name = document.getElementById("customerName").value.trim();
    const phone = document.getElementById("customerPhone").value.trim();
    const address = document.getElementById("customerAddress").value.trim();

    if (!name || !phone || !address) {
        alert("Моля, попълнете всички данни!");
        return;
    }

    // ПРОВЕРКА НА ТЕЛЕФОНА
    if (!/^\+359[0-9]{9}$/.test(phone)) {
        alert("Телефонът трябва да бъде във формат +359XXXXXXXXX!");
        return;
    }

    const total = cart.reduce(
        (sum, product) => sum + product.price, 0
    );

    const date = new Date().toLocaleString("bg-BG");

    const orderNumber = Math.floor(
        100000 + Math.random() * 900000
    );

    const receiptProducts = cart.map(product => `
        <p>
            ${product.emoji}
            ${escapeHTML(product.name)}
            - ${product.price.toFixed(2)} лв.
        </p>
    `).join("");

    // СЪЗДАВАНЕ НА БЕЛЕЖКАТА
    document.getElementById("receiptContent").innerHTML = `
        <hr>

        <p><b>Номер на поръчка:</b> ${orderNumber}</p>
        <p><b>Дата и час:</b> ${date}</p>

        <hr>

        <h3>ДАННИ НА КЛИЕНТА</h3>

        <p><b>Име:</b> ${escapeHTML(name)}</p>
        <p><b>Телефон:</b> ${escapeHTML(phone)}</p>
        <p><b>Адрес:</b> ${escapeHTML(address)}</p>

        <hr>

        <h3>ПОРЪЧАНИ ПРОДУКТИ</h3>

        ${receiptProducts}

        <hr>

        <h2>ОБЩО: ${total.toFixed(2)} лв.</h2>

        <p><b>Статус:</b> Нова поръчка</p>

        <hr>

        <p>Благодарим Ви за поръчката! ❤️</p>
        <p>Очакваме Ви отново!</p>
    `;

    document.getElementById("receipt").hidden = false;

    cart = [];
    showCart();

    document.getElementById("customerName").value = "";
    document.getElementById("customerPhone").value = "+359";
    document.getElementById("customerAddress").value = "";

    document.getElementById("receipt").scrollIntoView({
        behavior: "smooth"
    });
}

// ТЕЛЕФОНЕН НОМЕР С +359
const phoneInput = document.getElementById("customerPhone");

phoneInput.value = "+359";
phoneInput.maxLength = 13;

phoneInput.addEventListener("input", function () {
    let digits = this.value.replace(/\D/g, "");

    if (digits.startsWith("359")) {
        digits = digits.slice(3);
    }

    digits = digits.slice(0, 9);

    this.value = "+359" + digits;
});

phoneInput.addEventListener("keydown", function (event) {
    if (
        (event.key === "Backspace" || event.key === "Delete") &&
        this.selectionStart <= 4 &&
        this.selectionEnd <= 4
    ) {
        event.preventDefault();
    }
});

// СТАРТИРАНЕ
showProducts();
showCart();
