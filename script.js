const SERVER_URL = 'http://localhost:9201'
let playerId = null
let roomCode = null
let playerName = null
let stateIntervalCheck = null

//экранчики
const screens = {
    join: document.getElementById('screen-join'),
    waiting: document.getElementById('screen-waiting'),
    question: document.getElementById('screen-question'),
    results: document.getElementById('screen-results')
}

//переключения экранов
function showScreen(screenName) {
    for (const screen in screens) {
        screens[screen].classList.remove('active')
    }
    screens[screenName].classList.add('active')
}

async function joinRoom() {
    roomCode = document.getElementById('room-code').value.trim()
    playerName = document.getElementById('player_name').value.trim()

    if (!roomCode || !playerName) {
        document.getElementById('join_error').textContent = 'Иди заполняй поля. Иначе не поешь своих пельмешек'
        return;
    }

    try {
        const responce = await fetch('${SERVER_URL}/join', {
            method: 'POST',
            headers: {
                'Content-type' : 'application-json'

            },
            body: JSON.stringify({
                room:roomCode,
                name:playerName
            })
        });
        const data = await responce.json()

        if (!responce.ok) {
            throw new Error (data.error || 'Хз, но боюсь не получилось войти')
        }

        playerId = data.player_id;
        document.getElementById('display-room-code').textContent = roomCode;
        showScreen('waiting')

        startStateChecking();
    } catch(error) {
        document.getElementById('join_error').textContent = 'ОШИБКА: ${error.message}';
    }
}

function copyRoomCode() {
    navigator.clipboard.writeText(roomCode).then(() => {
        alert('Кодик ${roomCode} официально украден')
    });
}


async function checkRoomState() {
    
}

