// --- Состояния игры ---
const STATE = {
    MENU: 0,
    VIDEO: 1,
    GAMEPLAY: 2,
    GAMEOVER: 3
};

// --- Карта видеороликов ---
const VIDEO_MAP = {
    'intro': {
        ru: 'assets/videos/intro_ru.mp4',
        en: 'assets/videos/intro_en.mp4'
    },
    'rikki_dialog': {
        ru: 'assets/videos/rikki_dialog_ru.mp4',
        en: 'assets/videos/rikki_dialog_en.mp4'
    },
    'victory': {
        ru: 'assets/videos/victory_ru.mp4',
        en: 'assets/videos/victory_en.mp4'
    }
};

// --- Игровой контекст ---
const gameContext = {
    // Карта 8x6 (8 колонок, 6 строк)
    map: [
        ['tile_0_0', 'tile_1_0', 'tile_2_0', 'tile_3_0', 'tile_4_0', 'tile_5_0', 'tile_6_0', 'tile_7_0'],
        ['tile_0_1', 'tile_1_1', 'tile_2_1', 'tile_3_1', 'tile_4_1', 'tile_5_1', 'tile_6_1', 'tile_7_1'],
        ['tile_0_2', 'tile_1_2', 'tile_2_2', 'tile_3_2', 'tile_4_2', 'tile_5_2', 'tile_6_2', 'tile_7_2'],
        ['tile_0_3', 'tile_1_3', 'tile_2_3', 'tile_3_3', 'tile_4_3', 'tile_5_3', 'tile_6_3', 'tile_7_3'],
        ['tile_0_4', 'tile_1_4', 'tile_2_4', 'tile_3_4', 'tile_4_4', 'tile_5_4', 'tile_6_4', 'tile_7_4'],
        ['tile_0_5', 'tile_1_5', 'tile_2_5', 'tile_3_5', 'tile_4_5', 'tile_5_5', 'tile_6_5', 'tile_7_5'],
    ],

    // === Состояние показанных видео ===
    videosPlayed: {
        intro: false,
        rikki_dialog: false,
        victory: false
    },
    
    // === Флаг показа видео (блокирует игру) ===
    isVideoPlaying: false,
    
   // Игрок теперь создается в game.js
    player: null,
    
    // Массив NPC (будет заполняться позже)
    npcs: [],
    bullets: [],  // === МАССИВ ПУЛЬ ===

    // === Дрон и его пули ===
    dron: null,
    dronBullets: [],

    // Текущее состояние
    currentState: STATE.MENU,
    currentLanguage: 'ru',

    // === НОВОЕ: Хранит время входа и заспавненные конфиги для каждой локации ===
    locationStates: {},

    // === Система диалогов ===
    dialogSystem: null,

    // === НОВОЕ: Пули рикки-крысы ===
    rikkiBullets: [],

    // === НОВОЕ: Состояние таймера обратного отсчета ===
    countdownActive: false,
    countdownDuration: 10, // Длительность в секундах
    countdownStartTime: 0  // Timestamp начала отсчета
};

// === НОВОЕ: Конфигурация содержимого локаций ===
const LOCATION_DATA = {
    // Остальные локации можно добавлять сюда по мере необходимости
};

// Маппинг игровых направлений на ключи спрайтов в ATLAS_DATA
// Формат: игровое_направление → ключ_в_ATLAS_DATA
const DIRECTION_MAP = {
    0: '270',    // N (север, вверх) → спрайт 225°
    45: '315',   // NE → спрайт 270°
    90: '000',   // E (восток, вправо) → спрайт 315°
    135: '045',  // SE → спрайт 000°
    180: '090',  // S (юг, вниз) → спрайт 045°
    225: '135',  // SW → спрайт 090°
    270: '180',  // W (запад, влево) → спрайт 135°
    315: '225'   // NW → спрайт 180°
};

// --- Ресурсы ---
const resources = {
    back: null,
    front: null,
    atlas: null
};

// --- Звуки ---
const sounds = {
    fire: null,
    scream: null,
    dron: null,
    heels: null
};

// Загрузка всех звуков
function loadSounds() {
    sounds.fire = new Audio('assets/sounds/fire.ogg');
    sounds.fire.volume = 0.5;
    
    sounds.scream = new Audio('assets/sounds/scream.ogg');
    sounds.scream.volume = 0.7;
    
    sounds.dron = new Audio('assets/sounds/dron.ogg');
    sounds.dron.loop = true;
    sounds.dron.volume = 0.4;
    
    sounds.heels = new Audio('assets/sounds/samura.ogg');
    sounds.heels.loop = true;
    sounds.heels.volume = 0.5;
    
    sounds.samura = new Audio('assets/sounds/samura.ogg');
    sounds.samura.loop = true;
    sounds.samura.volume = 0.5;
    
    console.log('🔊 Звуки загружены');
}

// Вспомогательная функция для воспроизведения одноразовых звуков
// (создаём новый Audio каждый раз, чтобы можно было накладывать несколько)
function playSoundOnce(soundSrc, volume = 0.5) {
    const audio = new Audio(soundSrc);
    audio.volume = volume;
    audio.play().catch(e => console.warn('Звук заблокирован браузером:', e));
}