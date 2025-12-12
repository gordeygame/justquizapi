import time
from flask import Flask, request, jsonify, send_from_directory
import os

app = Flask(__name__, static_folder='static')

rooms = {}
room_counter = 1234

@app.route('/create', methods=['POST'])
def create():
    global room_counter
    room_code = str(room_counter)
    room_counter += 1

    rooms[room_code] = {
        "players": [],
        "state": "waiting",
        "current_question": 0,
        "questions": [
            {
                "text": "Если я хочу купить Spotify, потом вспоминаю что он заблокирован в стране, но я все равно хочу купить. Какой самый легкий вариант?",
                "answers": ["Включить VPN и не париться", "Не париться и купить", "А КАКАЯ ИМЕННО ПОДПИСКА?"],
                "correct_answer": 0
            },
            {
                "text": "Какой мем самый старый?",
                "answers": ["Ждун", "Превед", "Йода", "Троллфейс"],
                "correct_answer": 3
            }
        ],
        "start_time": None,  # время начала текущего вопроса
        "question_duration": 30  # длительность вопроса в секундах
    }

    return jsonify({
        'room': room_code,
        'message': 'Комната успешно создана'
    })

@app.route('/join', methods=['POST'])
def join():
    data = request.get_json()
    room_code = data.get('room')
    player_nick = data.get('name')

    if not room_code or not player_nick:
        return jsonify({'error': 'Не существует такого игрока или комнаты'}), 400
    
    if room_code not in rooms:
        return jsonify({'error': 'Комнаты не существует'}), 404
    
    player_id = len(rooms[room_code]['players'])
    rooms[room_code]['players'].append({
        "id": player_id,
        "nick": player_nick,
        "score": 0,
        'answer': None  # ответ на текущий вопрос
    })

    return jsonify({
        "player_id": player_id,
        "room_code": room_code
    })

@app.route('/state/<room>', methods=['GET'])
def state(room):
    if room not in rooms:
        return jsonify({'error': 'Такой комнаты не существует'}), 404
    
    # Если состояние "question", то вычисляем оставшееся время
    room_data = rooms[room]
    if room_data['state'] == 'question' and room_data['start_time'] is not None:
        elapsed = time.time() - room_data['start_time']
        remaining = max(0, room_data['question_duration'] - elapsed)
        # Добавляем оставшееся время в ответ
        room_data['remaining_time'] = remaining
    else:
        room_data['remaining_time'] = 0
    
    return jsonify(room_data)

@app.route('/start', methods=['POST'])
def start_game():
    data = request.get_json()
    room_code = data.get('room')

    if not room_code:
        return jsonify({'error': 'Укажите код комнаты'}), 400
    
    if room_code not in rooms:
        return jsonify({'error': 'Комната не найдена'}), 404
    
    room = rooms[room_code]
    if room['state'] != 'waiting':
        return jsonify({'error': 'Игра уже началась'}), 400
    
    # Начинаем первый вопрос
    room['state'] = 'question'
    room['current_question'] = 0
    room['start_time'] = time.time()
    room['answers'] = {}  # очищаем ответы на предыдущий вопрос

    return jsonify({'message': 'Игра началась', 'question': room['questions'][0]})

@app.route('/answer', methods=['POST'])
def answer():
    data = request.get_json()
    room_code = data.get('room')
    player_id = data.get('player_id')
    answer_index = data.get('answer')

    if not all([room_code, player_id is not None, answer_index is not None]):
        return jsonify({'error': 'Не хватает данных'}), 400
    
    if room_code not in rooms:
        return jsonify({'error': 'Комната не найдена'}), 404
    
    room = rooms[room_code]
    if room['state'] != 'question':
        return jsonify({'error': 'Сейчас нельзя отвечать'}), 400
    
    # Проверяем, что время не вышло
    if room['start_time'] is not None:
        elapsed = time.time() - room['start_time']
        if elapsed > room['question_duration']:
            return jsonify({'error': 'Время вышло'}), 400
    
    # Проверяем, что игрок существует
    if player_id < 0 or player_id >= len(room['players']):
        return jsonify({'error': 'Игрок не найден'}), 404
    
    # Записываем ответ
    room['answers'][player_id] = answer_index
    room['players'][player_id]['answer'] = answer_index

    return jsonify({'message': 'Ответ принят'})

@app.route('/reveal', methods=['POST'])
def reveal():
    data = request.get_json()
    room_code = data.get('room')

    if not room_code:
        return jsonify({'error': 'Укажите код комнаты'}), 400
    
    if room_code not in rooms:
        return jsonify({'error': 'Комната не найдена'}), 404
    
    room = rooms[room_code]
    if room['state'] != 'question':
        return jsonify({'error': 'Сейчас не вопрос'}), 400
    
    # Переводим в состояние results
    room['state'] = 'results'
    
    # Подсчитываем очки за этот вопрос
    current_q = room['current_question']
    correct_answer = room['questions'][current_q]['correct_answer']
    
    for player_id, answer in room['answers'].items():
        if answer == correct_answer:
            # Начисляем очки, например, 1000
            room['players'][player_id]['score'] += 1000
    
    return jsonify({
        'message': 'Результаты',
        'correct_answer': correct_answer,
        'scores': [p['score'] for p in room['players']]
    })

@app.route('/next', methods=['POST'])
def next_question():
    data = request.get_json()
    room_code = data.get('room')

    if not room_code:
        return jsonify({'error': 'Укажите код комнаты'}), 400
    
    if room_code not in rooms:
        return jsonify({'error': 'Комната не найдена'}), 404
    
    room = rooms[room_code]
    if room['state'] not in ['results', 'question']:
        return jsonify({'error': 'Нельзя перейти к следующему вопросу'}), 400
    
    # Переходим к следующему вопросу
    room['current_question'] += 1
    
    if room['current_question'] >= len(room['questions']):
        # Вопросы закончились
        room['state'] = 'finished'
        return jsonify({'message': 'Игра завершена', 'final_scores': [p['score'] for p in room['players']]})
    else:
        # Начинаем следующий вопрос
        room['state'] = 'question'
        room['start_time'] = time.time()
        room['answers'] = {}
        # Очищаем ответы игроков на предыдущий вопрос
        for player in room['players']:
            player['answer'] = None
        
        return jsonify({
            'message': 'Следующий вопрос',
            'question': room['questions'][room['current_question']]
        })
@app.route('/')
def serve_index():
    return send_from_directory('static', 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('static', path)


if __name__ == '__main__':
    if not os.path.exists('static'):
        os.makedirs('static')
    app.run(debug=True, port=9201, host='0.0.0.0')