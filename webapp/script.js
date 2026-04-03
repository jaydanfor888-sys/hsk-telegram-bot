let tg = window.Telegram.WebApp;
tg.expand(); // Открываем на весь экран

let userId = tg.initDataUnsafe?.user?.id || 12345; // Фолбэк для теста вне ТГ
let currentDay = 1;

let flashcards = [];
let currentIndex = 0;
let isFlipped = false;

// Элементы
const tabBtns = document.querySelectorAll('.tab-btn');
const tabContents = document.querySelectorAll('.tab-content');
const flashcard = document.getElementById('flashcard');
const controls = document.getElementById('card-controls');
const hint = document.querySelector('.hint');

// Переключение вкладок
tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        tabBtns.forEach(b => b.classList.remove('active'));
        tabContents.forEach(c => c.classList.remove('active'));
        
        btn.classList.add('active');
        document.getElementById(btn.dataset.target).classList.add('active');
    });
});

// Загрузка данных с сервера
async function loadData() {
    try {
        // Получаем настройки юзера
        let userRes = await fetch(`/api/user?user_id=${userId}`);
        let userData = await userRes.json();
        
        if (userData && !userData.error) {
            currentDay = userData.current_day;
            document.getElementById('morn-time').value = userData.morning_time;
            document.getElementById('day-time').value = userData.day_time;
            document.getElementById('eve-time').value = userData.evening_time;
        }

        document.getElementById('day-header').innerText = `⏳ Слова (День ${currentDay})`;

        // Получаем карточки на текущий день
        let cardRes = await fetch(`/api/flashcards?day=${currentDay}`);
        flashcards = await cardRes.json();
        
        if (flashcards.length > 0) {
            showCard();
        } else {
            document.getElementById('flashcard').classList.add('hidden');
            hint.innerText = "На сегодня слов нет!";
        }
    } catch (e) {
        console.error(e);
        hint.innerText = "Ошибка загрузки данных.";
    }
}

// Функционал Flashcards
function showCard() {
    if (currentIndex >= flashcards.length) {
        document.querySelector('.flashcard-container').classList.add('hidden');
        controls.classList.add('hidden');
        document.getElementById('completed-state').classList.remove('hidden');
        tg.HapticFeedback.notificationOccurred('success');
        return;
    }

    const card = flashcards[currentIndex];
    document.getElementById('card-hanzi').innerText = card.hanzi;
    document.getElementById('card-pinyin').innerText = card.pinyin;
    document.getElementById('card-meaning').innerText = card.meaning;
    
    flashcard.classList.remove('flipped');
    isFlipped = false;
    controls.classList.add('hidden');
    hint.style.display = 'block';
}

flashcard.addEventListener('click', (e) => {
    // Не переворачиваем карточку, если нажали на кнопку звука
    if (e.target.id === 'btn-speak') return;

    if (!isFlipped) {
        flashcard.classList.add('flipped');
        isFlipped = true;
        controls.classList.remove('hidden');
        hint.style.display = 'none';
        tg.HapticFeedback.impactOccurred('light');
    }
});

document.getElementById('btn-speak').addEventListener('click', () => {
    if (currentIndex < flashcards.length) {
        const hanzi = flashcards[currentIndex].hanzi;
        const utterance = new SpeechSynthesisUtterance(hanzi);
        utterance.lang = 'zh-CN';
        // Немного замедляем речь для лучших результатов в обучении
        utterance.rate = 0.85; 
        window.speechSynthesis.speak(utterance);
    }
});

document.getElementById('btn-forgot').addEventListener('click', () => {
    // В реальном Anki карточка уходит в конец колоды
    flashcards.push(flashcards[currentIndex]); 
    currentIndex++;
    showCard();
});

document.getElementById('btn-remembered').addEventListener('click', () => {
    currentIndex++;
    showCard();
});

// Сохранение настроек
document.getElementById('save-settings').addEventListener('click', async () => {
    const morn = document.getElementById('morn-time').value;
    const day = document.getElementById('day-time').value;
    const eve = document.getElementById('eve-time').value;
    
    const status = document.getElementById('save-status');

    try {
        let res = await fetch('/api/settings', {
            method: 'POST',
            body: JSON.stringify({
                user_id: userId,
                morning_time: morn,
                day_time: day,
                evening_time: eve
            })
        });
        
        if (res.ok) {
            status.innerText = "✅ Настройки сохранены!";
            tg.HapticFeedback.notificationOccurred('success');
            setTimeout(() => { status.innerText = ""; }, 3000);
            
            // Если бот запущен, можно послать данные закрыв WebApp
            // tg.close();
        }
    } catch(e) {
        status.innerText = "❌ Ошибка соединения.";
    }
});

// Старт
loadData();
