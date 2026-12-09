
// =====================================
// LAVKA26ZAIMOV - ADMIN PANEL
// =====================================

// Зареждане на данните
function loadData(key, fallback) {
    try {
        const data = JSON.parse(localStorage.getItem(key));
        return data ?? fallback;
    } catch {
        return fallback;
    }
}

let contents = loadData("lavka_contents", []);
let users = loadData("lavka_users", [
    {
        name: "Иван Иванов",
        email: "ivan@gmail.com",
        status: "Активен"
    },
    {
        name: "Петър Петров",
        email: "petar@gmail.com",
        status: "Активен"
    },
    {
        name: "Мария Георгиева",
        email: "maria@gmail.com",
        status: "Активен"
    }
]);

let messages = loadData("lavka_messages", []);

let activities = loadData("lavka_activities", []);


// =====================================
// ЕЛЕМЕНТИ
// =====================================

const sidebar = document.getElementById("sidebar");
const navLinks = document.querySelectorAll(".nav-link");
const pages = document.querySelectorAll(".page");

const modal = document.getElementById("contentModal");
const contentForm = document.getElementById("contentForm");


// =====================================
// НАВИГАЦИЯ
// =====================================

const pageTitles = {
    dashboard: "Табло",
    content: "Съдържание",
    users: "Потребители",
    messages: "Съобщения",
    settings: "Настройки"
};

function openPage(pageName) {

    const targetPage = document.getElementById(pageName);

    if (!targetPage) return;

    // Скриване на всички страници
    pages.forEach(page => {
        page.classList.remove("active");
    });

    // Премахване на активните бутони
    navLinks.forEach(link => {
        link.classList.remove("active");
    });

    // Отваряне на избраната страница
    targetPage.classList.add("active");

    const activeLink = document.querySelector(
        `.nav-link[data-page="${pageName}"]`
    );

    if (activeLink) {
        activeLink.classList.add("active");
    }

    // Промяна на заглавието
    document.getElementById("pageTitle").textContent =
        pageTitles[pageName] || "Администрация";

    // Зареждане на информацията
    if (pageName === "dashboard") updateDashboard();
    if (pageName === "content") renderContents();
    if (pageName === "users") renderUsers();
    if (pageName === "messages") renderMessages();
    if (pageName === "settings") loadSettings();

    // Затваряне на менюто на телефон
    sidebar.classList.remove("open");

    window.scrollTo(0, 0);
}


// Събития за навигацията
navLinks.forEach(link => {
    link.addEventListener("click", () => {
        openPage(link.dataset.page);
    });
});


// =====================================
// МОБИЛНО МЕНЮ
// =====================================

document.getElementById("menuBtn").addEventListener("click", () => {
    sidebar.classList.toggle("open");
});


// =====================================
// LOCAL STORAGE
// =====================================

function saveData() {
    localStorage.setItem(
        "lavka_contents",
        JSON.stringify(contents)
    );

    localStorage.setItem(
        "lavka_users",
        JSON.stringify(users)
    );

    localStorage.setItem(
        "lavka_messages",
        JSON.stringify(messages)
    );

    localStorage.setItem(
        "lavka_activities",
        JSON.stringify(activities)
    );
}


// =====================================
// ИСТОРИЯ НА ДЕЙСТВИЯТА
// =====================================

function addActivity(text) {
    activities.unshift({
        text: text,
        date: new Date().toLocaleString("bg-BG")
    });

    activities = activities.slice(0, 10);

    saveData();
    renderActivities();
}

function renderActivities() {
    const container = document.getElementById("activityList");

    if (!activities.length) {
        container.innerHTML =
            '<p class="empty">Няма извършени действия.</p>';
        return;
    }

    container.innerHTML = activities.map(activity => `
        <div class="activity-item">
            <strong>${escapeHTML(activity.text)}</strong>
            <p>${escapeHTML(activity.date)}</p>
        </div>
    `).join("");
}


// =====================================
// ТАБЛО
// =====================================

function updateDashboard() {
    document.getElementById("contentCount").textContent =
        contents.length;

    document.getElementById("userCount").textContent =
        users.length;

    document.getElementById("messageCount").textContent =
        messages.length;

    renderActivities();
}


// =====================================
// ЗАЩИТА НА ТЕКСТА
// =====================================

function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}


// =====================================
// СЪДЪРЖАНИЕ
// =====================================

function renderContents(search = "") {

    const table = document.getElementById("contentTable");
    const empty = document.getElementById("contentEmpty");

    const filtered = contents.filter(item => {
        return (
            item.title.toLowerCase().includes(search.toLowerCase()) ||
            item.description.toLowerCase().includes(search.toLowerCase())
        );
    });

    if (filtered.length === 0) {
        table.innerHTML = "";
        empty.hidden = false;

        empty.textContent = search
            ? "Няма намерени резултати."
            : "Все още няма добавено съдържание.";

        return;
    }

    empty.hidden = true;

    table.innerHTML = filtered.map(item => `
        <tr>
            <td><strong>${escapeHTML(item.title)}</strong></td>

            <td>${escapeHTML(item.description)}</td>

            <td>${escapeHTML(item.date || "-")}</td>

            <td>
                <button
                    class="action-btn edit-btn"
                    data-action="edit"
                    data-id="${item.id}">
                    Редактирай
                </button>

                <button
                    class="action-btn delete-btn"
                    data-action="delete"
                    data-id="${item.id}">
                    Изтрий
                </button>
            </td>
        </tr>
    `).join("");
}


// =====================================
// ОТВАРЯНЕ НА ПРОЗОРЕЦА
// =====================================

function closeModal() {
    modal.classList.remove("show");
    contentForm.reset();
    document.getElementById("editId").value = "";
}

document.getElementById("addContent").addEventListener("click", () => {

    contentForm.reset();

    document.getElementById("editId").value = "";

    document.getElementById("modalTitle").textContent =
        "Добавяне на съдържание";

    modal.classList.add("show");
});

document.getElementById("closeModal").addEventListener(
    "click",
    closeModal
);

document.getElementById("cancelModal").addEventListener(
    "click",
    closeModal
);

// Затваряне при натискане извън прозореца
modal.addEventListener("click", event => {
    if (event.target === modal) {
        closeModal();
    }
});


// =====================================
// ДОБАВЯНЕ И РЕДАКТИРАНЕ
// =====================================

contentForm.addEventListener("submit", event => {

    event.preventDefault();

    const id = document.getElementById("editId").value;

    const title = document.getElementById("itemTitle")
        .value.trim();

    const description = document.getElementById("itemDescription")
        .value.trim();

    if (!title || !description) {
        alert("Моля, попълнете всички полета!");
        return;
    }

    if (id) {

        const item = contents.find(
            item => item.id === Number(id)
        );

        if (!item) return;

        item.title = title;
        item.description = description;

        addActivity("Редактирано съдържание: " + title);

    } else {

        contents.push({
            id: Date.now(),
            title: title,
            description: description,
            date: new Date().toLocaleDateString("bg-BG")
        });

        addActivity("Добавено съдържание: " + title);
    }

    saveData();
    renderContents();
    updateDashboard();

    closeModal();
});


// =====================================
// РЕДАКТИРАНЕ И ИЗТРИВАНЕ
// =====================================

document.getElementById("contentTable").addEventListener(
    "click",
    event => {

        const button = event.target.closest("button[data-action]");

        if (!button) return;

        const id = Number(button.dataset.id);
        const action = button.dataset.action;

        const item = contents.find(item => item.id === id);

        if (!item) return;

        // ИЗТРИВАНЕ
        if (action === "delete") {

            const confirmed = confirm(
                "Сигурни ли сте, че искате да изтриете съдържанието?"
            );

            if (!confirmed) return;

            contents = contents.filter(item => item.id !== id);

            saveData();
            renderContents();
            updateDashboard();

            addActivity("Изтрито съдържание: " + item.title);
        }

        // РЕДАКТИРАНЕ
        if (action === "edit") {

            document.getElementById("editId").value = item.id;

            document.getElementById("itemTitle").value =
                item.title;

            document.getElementById("itemDescription").value =
                item.description;

            document.getElementById("modalTitle").textContent =
                "Редактиране на съдържание";

            modal.classList.add("show");
        }
    }
);


// =====================================
// ТЪРСАЧКА ЗА СЪДЪРЖАНИЕ
// =====================================

document.getElementById("searchContent").addEventListener(
    "input",
    event => {
        renderContents(event.target.value);
    }
);


// =====================================
// ПОТРЕБИТЕЛИ
// =====================================

function renderUsers(search = "") {

    const table = document.getElementById("usersTable");
    const empty = document.getElementById("usersEmpty");

    const filtered = users.filter(user => {
        return (
            user.name.toLowerCase().includes(search.toLowerCase()) ||
            user.email.toLowerCase().includes(search.toLowerCase())
        );
    });

    if (!filtered.length) {
        table.innerHTML = "";
        empty.hidden = false;
        return;
    }

    empty.hidden = true;

    table.innerHTML = filtered.map(user => `
        <tr>
            <td>${escapeHTML(user.name)}</td>
            <td>${escapeHTML(user.email)}</td>
            <td>
                <span class="status">${escapeHTML(user.status)}</span>
            </td>
        </tr>
    `).join("");
}

document.getElementById("searchUsers").addEventListener(
    "input",
    event => {
        renderUsers(event.target.value);
    }
);


// =====================================
// СЪОБЩЕНИЯ
// =====================================

function renderMessages() {

    const container = document.getElementById("messagesList");

    if (!messages.length) {
        container.innerHTML =
            '<p class="empty">Все още няма получени съобщения.</p>';
        return;
    }

    container.innerHTML = messages.map(message => `
        <div class="message-card">
            <h4>${escapeHTML(message.name)}</h4>

            <p>Имейл: ${escapeHTML(message.email)}</p>

            <p>${escapeHTML(message.text)}</p>
        </div>
    `).join("");
}


// =====================================
// НАСТРОЙКИ
// =====================================

function loadSettings() {

    document.getElementById("siteName").value =
        localStorage.getItem("lavka_siteName") || "Lavka26Zaimov";

    document.getElementById("siteEmail").value =
        localStorage.getItem("lavka_siteEmail") || "";

    document.getElementById("siteDescription").value =
        localStorage.getItem("lavka_siteDescription") || "";
}

document.getElementById("saveSettings").addEventListener(
    "click",
    () => {

        const name = document.getElementById("siteName")
            .value.trim();

        const email = document.getElementById("siteEmail")
            .value.trim();

        const description = document.getElementById("siteDescription")
            .value.trim();

        if (!name) {
            alert("Въведете име на сайта!");
            return;
        }

        localStorage.setItem("lavka_siteName", name);
        localStorage.setItem("lavka_siteEmail", email);
        localStorage.setItem("lavka_siteDescription", description);

        document.getElementById("settingsStatus").textContent =
            "Промените са запазени успешно!";

        addActivity("Променени настройки на сайта.");
    }
);


// =====================================
// ИЗХОД
// =====================================

document.getElementById("logout").addEventListener("click", () => {

    const confirmed = confirm(
        "Сигурни ли сте, че искате да излезете?"
    );

    if (confirmed) {
        alert(
            "Тук ще бъде свързана страницата за вход след изграждането на системата за автентикация."
        );
    }
});


// =====================================
// СТАРТИРАНЕ
// =====================================

function init() {

    loadSettings();

    renderContents();
    renderUsers();
    renderMessages();

    updateDashboard();

    openPage("dashboard");
}

init();
