import telebot
from telebot import types
import pandas as pd
import os
import warnings
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
from dateutil.parser import parse as parse_datetime
import matplotlib.pyplot as plt

# Отключаем FutureWarning
warnings.simplefilter(action='ignore', category=FutureWarning)

bot = telebot.TeleBot('8018584547:AAEx5yitJ4_03Szmn12d8sTb9kx_oeEGfPA')

# Инициализация планировщика
scheduler = BackgroundScheduler()
scheduler.start()

BASE_DIR = os.path.dirname(os.path.abspath(__file__)) # Когда планировщик выполняет функции относительный путь не работает, так как планировщик не находится в рабочей директории

# Хранилище задач (для удобства управления)
scheduled_jobs = {}  # {job_id: user_id}

# Словарь с допустимыми логинами и паролями
AUTHORIZED_USERS = {
    "Admin": "123",
    "Repair-electric": "321",
    "Repair-mechanic": "231",
    "Operator": "132"
}

# Глобальная переменная для хранения логина текущего пользователя
current_login = None
# Глобальные переменные для выполнения функций
next_func = None
next_func3 = None
next_path = None
next_keys = None
third_arg = None
ch_prob = True
tm_or_narabotka_or_set = None # График ТО или График по наработке или График настройки
last_vvod = None

user_states = {}  # Словарь для хранения текущего состояния пользователя
user_logins = {}  # Словарь для хранения логинов пользователей

keys_empl = ['Идентификатор', 'ФИО', 'Должность', 'Номер телефона', 'Начало смены', 'Конец смены', 'Оборудование',
             'Тип узлов', 'Компетентность', 'Обучен', 'Допуск получен']
keys_instr = ['Номер', 'Инструкция', 'Название оборудования', 'Ключевые слова']
keys_TM = ['Номер', 'Название узла', 'Тип узла', 'Тип мониторинга', 'Дата план.', 'Время план.', 'Ответственный',
           'Необходимые работы', 'Инструкция']
keys_set = ['Номер', 'Название оборудования', 'Дата план.', 'Время план.', 'Ответственный', 'Необходимые работы',
            'Инструкция']
keys_equip = ['Номер', 'Номера узлов', 'Название оборудования', 'Отв. сотрудник']
keys_knot = ['Номер', 'Название узла', 'Тип узла']
keys_vozm_neispr = ['Номер', 'Номер узла', 'Неисправность', 'Меры по исправлению']
keys_events_equip = ['Дата план.', 'Дата факт.', 'Время план.', 'Время факт.', 'Номер оборудования', 'Название узла', 'Тип события',
                     'Ответственный', 'Проведённые работы']
keys_bid = ['Номер', 'Заявитель', 'Номер телефона заявителя', 'Ответственный', 'Название оборудования', 'Описание неполадки', 'Дата обнаружения', 'Время обнаружения']

keys_job = ['Номер графика', 'Номер job']

keys_events_TM = ['Номер','Название узла','Тип узла','Тип мониторинга','Дата план.','Время план.','Дата факт.','Время факт.','Ответственный','Проведённые работы']

keys_events_set = ['Номер','Название оборудования','Дата план.','Время план.','Дата факт.','Время факт.','Ответственный','Проведённые работы','Были поломки?']

keys_data_proved_neispr = ['Название узла','Описание поломки','Проведённые работы по починке','Ответственный за починку','Дата обнаружения','Время обнаружения','Дата устранения','Время устранения']

keys_data_neispr = ['Номер','Название оборудования','Название узла','Описание поломки','Проведённые работы по починке','Ответственный за починку','Дата обнаружения','Время обнаружения','Дата устранения','Время устранения']

def create_file_in_folder(folder_path, file_name):
    # folder_path- Путь к новой папке

    # Создание папки (если она еще не существует)
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)  # os.makedirs создает папку, включая родительские директории при необходимости

    # Путь к файлу внутри папки
    file_path = os.path.join(folder_path, file_name)

    # Создание файла и запись данных в него
    open(file_path, 'a', encoding='utf-8').close()

def add_row_to_table(file_path, row):
    global next_keys

    try:
        df = pd.read_csv(file_path, sep=',', header=0, on_bad_lines='skip')
    except pd.errors.EmptyDataError:
        # Если файл пустой, создаем пустой DataFrame
        df = pd.DataFrame()

    # Создание словаря из строчки
    values = row.split(',')
    new_row = dict(zip(next_keys, values))

    # Добавление новой строки
    new_row_df = pd.DataFrame([new_row])
    df = pd.concat([df, new_row_df], ignore_index=True)

    df.to_csv(file_path, index=False, encoding='utf-8')

    return "\nЗапись успешно вставлена"

def delete_row_from_table(file_path, id):
    try:
        df = pd.read_csv(file_path, sep=',', header=0, on_bad_lines='skip')
    except pd.errors.EmptyDataError:
        print(f"Файл '{file_path}' пустой. Удаление невозможно.")
        return

    if str(id) not in df.iloc[:, 0].astype(str).values:
        print(f"ID {id} не найден в файле '{file_path}'.")
        return f"ID {id} не найден в файле '{file_path}'"

    # Удаляем строку с первым столбцом = id
    df = df[df.iloc[:, 0].astype(str) != str(id)]

    # Сохраняем обновленный DataFrame обратно в файл
    df.to_csv(file_path, index=False, encoding='utf-8')

    print(f"\nСтрока успешно удалена из файла '{file_path}'.")

    return "\nСтрока успешно удалена из файла"

def change_row_in_table(file_path, row):
    global next_keys

    try:
        df = pd.read_csv(file_path, sep=',', header=0, on_bad_lines='skip')
    except pd.errors.EmptyDataError:
        print(f"Файл '{file_path}' пустой. Замена невозможна.")
        return

    values = row.split(',')
    # Проверяем соответствие количества значений и ключей
    if len(values) != len(next_keys):
        print(f"Количество значений ({len(values)}) не совпадает с количеством ключей ({len(next_keys)}).")
        return f"Количество значений ({len(values)}) не совпадает с количеством ключей ({len(next_keys)})"

    # Создание словаря из строчки
    new_row = dict(zip(next_keys, values))

    # Получение ID через преобразование словаря в список ключей и взятие из new_row значения по первому ключу
    id = new_row[list(new_row.keys())[0]]

    if str(id) not in df.iloc[:, 0].astype(str).values:
        print(f"ID {id} не найден в файле '{file_path}'.")
        return

    # Обновляем строку в DataFrame
    df.loc[df.iloc[:, 0].astype(str) == str(id), next_keys] = values

    df.to_csv(file_path, index=False, encoding='utf-8')

    print(f"\nСтрока успешно изменена в файле '{file_path}'.")

    return "\nСтрока успешно изменена в файле"

def search_row_in_table(file_path, search_word, column_index = 0):
    try:
        df = pd.read_csv(file_path, sep=',', header=0, on_bad_lines='skip')
    except pd.errors.EmptyDataError:
        print(f"Файл '{file_path}' пустой. Поиск невозможен.")
        return

    column_name = df.columns[int(column_index) - 1]

    # Фильтруем строки, содержащие нужное слово в указанном столбце
    filtered_rows = df[df[column_name].astype(str).str.contains(search_word, na=False, case=False)]

    # Печатаем отфильтрованные строки
    if not filtered_rows.empty:
        result_str = ""

        for idx, row in filtered_rows.iterrows():
            # Преобразуем строку в словарь или транспонированный DataFrame
            result = row.to_dict()  # или row.to_frame().T для DataFrame

            # Выводим в консоль
            for key, value in result.items():
                result_str += f"{key}: {value}\n"
            result_str += "\n"

        return result_str
    else:
        return

def search_in_instr_keys(file_path, search_word):
    try:
        df = pd.read_csv(file_path, sep=',', header=0, on_bad_lines='skip')
    except pd.errors.EmptyDataError:
        print(f"Файл '{file_path}' пустой. Поиск невозможен.")
        return []

    # Получаем имя последнего столбца
    last_column = df.columns[-1]

    # Фильтруем: проверяем, содержится ли search_word в списке, разделённого запятой
    def contains_word(value):
        if pd.isna(value):
            return False
        parts = str(value).split(",")
        return any(search_word.lower() == part.strip().lower() for part in parts)

    filtered_rows = df[df[last_column].apply(contains_word)]

    # Формируем результат
    if not filtered_rows.empty:
        result_str = ""

        for idx, row in filtered_rows.iterrows():
            result = row.to_dict()
            for key, value in result.items():
                result_str += f"{key}: {value}\n"
            result_str += "\n"

        return result_str
    else:
        print("Нет строк, соответствующих критериям.")
        return "\nНет строк, соответствующих критериям"

def search_in_all_intsr_keys(file_path, search_word):
    result = ""
    #Собираем названия только файлов в папке
    files = [f for f in os.listdir(file_path) if os.path.isfile(os.path.join(file_path, f))]

    for i in files:
        result += f"В {i.split('.')[0]}:\n"
        result += str(search_in_instr_keys(f"{file_path}/{i}", search_word))
        result += '\n'

    return result

def choose_equip(number):
    try:
        df_equip = pd.read_csv("./Tables/Список оборудований.txt", sep=',', header=0, on_bad_lines='skip')
    except pd.errors.EmptyDataError:
        print(f"Файл '{'./Tables/Список оборудований.txt'}' пустой. Поиск невозможен.")
        return pd.DataFrame()  # Возвращаем пустой DataFrame

    # Находим запись по номеру оборудования
    match = df_equip[df_equip.iloc[:, 0].astype(str) == str(number)]

    if match.empty:
        print(f"Оборудование с номером {number} не найдено")
        return pd.DataFrame()  # Возвращаем пустой DataFrame

    nodes_str = match.iloc[0, 1]  # Получаем строку с номерами узлов (через точку с запятой)
    node_numbers = [n.strip() for n in nodes_str.split(';')]  # Разбиваем на номера узлов

    try:
        # Открываем "Список узлов.txt"
        df_nodes = pd.read_csv("./Tables/Список узлов.txt", sep=',', header=0, on_bad_lines='skip')

        # Фильтруем строки из df_nodes, где номер узла содержится в списке node_numbers
        result_df = df_nodes[df_nodes.iloc[:, 0].astype(str).isin(node_numbers)]

        return result_df.reset_index(drop=True)

    except Exception as e:
        print(f"Ошибка при чтении узлов: {e}")
        return pd.DataFrame()

def choose_knot_prob(number):
    return search_row_in_table("./Tables/Возможные неисправности.txt", number, 2)

# Функция рассылки
def send_scheduled_message(job_id, user_id, message_text):
    global last_vvod
    try:
        df = pd.read_csv(os.path.join(BASE_DIR, "график-job.txt"), sep=',', header=0, on_bad_lines='skip')
        shedule_id = df[df['Номер job'] == job_id]['Номер графика'].iloc[0]

        if tm_or_narabotka_or_set == "tm" or tm_or_narabotka_or_set == "narabotka":
            df = pd.read_csv(os.path.join(BASE_DIR, "Tables", "График ТО.txt"), sep=',', header=0, on_bad_lines='skip')
        elif tm_or_narabotka_or_set == "set":
            df = pd.read_csv(os.path.join(BASE_DIR, "Tables", "График настроек.txt"), sep=',', header=0, on_bad_lines='skip')

        df = df[df['Номер'] == shedule_id]
        if df.empty:
            raise ValueError("Не найдено записей для заданного графика")
        row = df.iloc[0]

        last_vvod = ', '.join(str(value) for value in row)
        keys = []
        markup = types.InlineKeyboardMarkup()
        button = types.InlineKeyboardButton("Выполнил", callback_data="details")
        markup.add(button)
        if tm_or_narabotka_or_set == "tm" or tm_or_narabotka_or_set == "narabotka":
            keys = keys_TM
            new_df = pd.DataFrame([row], columns=keys)
            send_table_as_image(user_id, new_df, "У вас запланировано техническое обслуживание!", markup)
        elif tm_or_narabotka_or_set == "set":
            keys = keys_set
            new_df = pd.DataFrame([row], columns=keys)
            send_table_as_image(user_id, new_df, "У вас запланирована настройка оборудования!", markup)

        delete_row_from_table(os.path.join(BASE_DIR, "Tables", "График ТО.txt"), shedule_id)
        delete_row_from_table(os.path.join(BASE_DIR, "график-job.txt"), shedule_id)
        print(f"[Задача {job_id}] Сообщение отправлено пользователю {user_id}")
    except Exception as e:
        print(f"[Задача {job_id}] Ошибка при отправке сообщения: {e}")

def add_schedule(message):
    global tm_or_narabotka_or_set
    try:
        args = message.text.split(',', maxsplit=8)
        len_str = 0

        if args[3] == "По графику":
            tm_or_narabotka_or_set = "tm"
            len_str = 9
            data_str = args[4]
            time_str = args[5]
        elif args[3] == "По наработке":
            tm_or_narabotka_or_set = "narabotka"
            len_str = 9
            data_str = args[4]
            time_str = args[5]
        else:
            tm_or_narabotka_or_set = "set"
            len_str = 7
            data_str = args[2]
            time_str = args[3]

        if len(args) < len_str:
            bot.reply_to(message, "Мало аргументов")
            print(message, "Мало аргументов")
            return

        try:
            # Парсим дату и время из строки
            scheduled_time = parse_datetime(data_str + " " + time_str)
        except Exception as e:
            print(f"Ошибка разбора даты: {e}. Используйте формат: DD.MM.YYYY HH:MM")
            return f"Ошибка разбора даты: {e}. Используйте формат: DD.MM.YYYY HH:MM"

        if scheduled_time < datetime.now():
            print("Дата должна быть в будущем.")
            return "Дата должна быть в будущем."

        job_id = f"job_{message.chat.id}_{len(scheduled_jobs)}"

        # Добавляем задачу в планировщик
        scheduler.add_job(
            send_scheduled_message,
            trigger='date',
            run_date=scheduled_time,
            id=job_id,
            args=[job_id, message.chat.id, message.text]
        )

        scheduled_jobs[job_id] = message.chat.id

        try:
            df = pd.read_csv("./график-job.txt", sep=',', header=0, on_bad_lines='skip')
        except pd.errors.EmptyDataError:
            # Если файл пустой, создаем пустой DataFrame
            df = pd.DataFrame()

        # Создание словаря из строчки
        values = [args[0], job_id]
        new_row = dict(zip(keys_job, values))

        # Добавление новой строки
        new_row_df = pd.DataFrame([new_row])
        df = pd.concat([df, new_row_df], ignore_index=True)

        df.to_csv("./график-job.txt", index=False, encoding='utf-8')

        print(message, f"Сообщение запланировано на {time_str}.\nID задачи: {job_id}")
    except ValueError:
        print(message, "Неверный формат времени. Используйте hh:mm")

def delete_schedule(knot_id):
    df = pd.read_csv("график-job.txt")

    # Фильтруем строки, где первый столбец равен названию графика
    job_id = df[df['Номер графика'] == knot_id]['Номер job'].values
    if len(job_id) > 0:
        print(f"Значение для '{knot_id}': {job_id[0]}")
        # Удаляем найденную строку
        df = df[df['Название графика'] != knot_id]

        # Сохраняем обновлённый DataFrame обратно в CSV
        df.to_csv("график-job.txt", index=False)
        if job_id[0] in scheduled_jobs:
            try:
                scheduler.remove_job(job_id[0])
                del scheduled_jobs[job_id[0]]
                print(f"Задача {job_id[0]} удалена.")
            except Exception as e:
                print(f"Ошибка при удалении задачи: {e}")
        else:
            print("Задача не найдена.")
    else:
        print(f"График '{knot_id}' не найден.")

def change_schedule(message):
    args = message.text.split(',', maxsplit=8)
    if len(args) < 9:
        bot.reply_to(message, "Мало аргументов")
        print(message, "Мало аргументов")
        return
    name_knot = args[1]
    delete_schedule(name_knot)
    add_schedule(message)

def send_table_as_image(chat_id, df, title, markup):
    fig, ax = plt.subplots(figsize=(len(df.columns) * 2, len(df) * 0.5 + 1))
    ax.axis('off')
    ax.set_title(title, fontsize=14, fontweight='bold')

    table = ax.table(cellText=df.values,
                     colLabels=df.columns,
                     loc='center',
                     cellLoc='center')

    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1.2, 1.2)

    # Автоматическая подгонка ширины столбцов
    for i in range(len(df.columns)):
        table.auto_set_column_width(i)

    image_path = f"{title}.png"
    plt.savefig(image_path, bbox_inches='tight')
    plt.close()

    with open(image_path, 'rb') as img:
        bot.send_photo(chat_id, img, caption= title, reply_markup=markup)

@bot.message_handler(commands=['start'])
def start(message):
    # Создать таблицы
    create_file_in_folder("./Tables/", "Сотрудники.txt")
    create_file_in_folder("./Tables/", "График ТО.txt")
    create_file_in_folder("./Tables/", "График настроек.txt")
    create_file_in_folder("./Tables/", "Список оборудований.txt")
    create_file_in_folder("./Tables/", "Список узлов.txt")
    create_file_in_folder("./Tables/", "Возможные неисправности.txt")
    create_file_in_folder("./Tables/", "История оборудований.txt")
    create_file_in_folder("./Tables/", "Заявки.txt")
    create_file_in_folder("./Tables/", "Данные о проведённых ТО.txt")
    create_file_in_folder("./Tables/", "Данные проведённых настроек.txt")
    create_file_in_folder("./Tables/", "Данные о неисправностях.txt")

    create_file_in_folder("./Tables/Инструкции", "Настройка оборудования.txt")
    create_file_in_folder("./Tables/Инструкции", "ТО узлов.txt")
    create_file_in_folder("./Tables/Инструкции", "Электрика.txt")
    create_file_in_folder("./Tables/Инструкции", "Механика.txt")

    create_file_in_folder("./Tables/Отчёты", "ТО по Графику.txt")
    create_file_in_folder("./Tables/Отчёты", "ТО по Наработке.txt")
    create_file_in_folder("./Tables/Отчёты", "Настройка оборудования.txt")
    create_file_in_folder("./Tables/Отчёты", "Неисправности.txt")

    # Файл хранит номер узла и соответствующий номер job для планировщика
    create_file_in_folder("./", "график-job.txt")

    user_id = message.from_user.id
    user_states[user_id] = "WAITING_FOR_LOGIN"  # Устанавливаем состояние "ожидание логина"
    bot.send_message(user_id, "Введите ваш логин:")

# Обработчик текстовых сообщений
@bot.message_handler(func=lambda message: True)
def handle_message(message):
    user_id = message.chat.id
    text = message.text

    global current_login

    global next_func
    global next_func3
    global next_path
    global next_keys

    global third_arg
    global ch_prob

    if next_func == add_schedule:
        next_func(message)
        result = str(add_row_to_table(next_path, text))
        bot.send_message(user_id, result)

    elif next_func == delete_schedule:
        next_func(text)
        result = str(delete_row_from_table(next_path, text))
        bot.send_message(user_id, result)

    elif next_func == change_schedule:
        next_func(message)
        result = str(change_row_in_table(next_path, text))
        bot.send_message(user_id, result)

    elif next_func == choose_equip:
        result = next_func(text)
        markup = types.InlineKeyboardMarkup()
        if ch_prob == True:
            btn2 = types.InlineKeyboardButton('Выбрать', callback_data='prob_ch_knot')
            markup.row(btn2)
        elif ch_prob == False:
            btn2 = types.InlineKeyboardButton('Добавить', callback_data='admin_knot_add')
            btn3 = types.InlineKeyboardButton('Удалить', callback_data='admin_knot_del')
            btn4 = types.InlineKeyboardButton('Изменить', callback_data='admin_knot_change')
            markup.row(btn2, btn3, btn4)
        send_table_as_image(message.chat.id, result, "Список узлов", markup)

    elif next_func == choose_knot_prob:
        result = next_func(text)
        markup = types.InlineKeyboardMarkup()
        btn1 = types.InlineKeyboardButton('Добавить', callback_data='admin_prob_add')
        btn2 = types.InlineKeyboardButton('Удалить', callback_data='admin_prob_del')
        btn3 = types.InlineKeyboardButton('Изменить', callback_data='admin_prob_change')
        markup.row(btn1, btn2, btn3)
        bot.send_message(user_id, f'Несоответствия в работе узлов:\n{result}', reply_markup=markup)

    elif next_func is not None:
        print(text)
        result = str(next_func(next_path, text))
        bot.send_message(user_id, result)

    elif next_func3 is not None:
        parts = text.split(',', maxsplit=1)

        if len(parts) == 2:
            arg1, arg2 = parts
        else:
            arg1 = parts[0]
            arg2 = third_arg

        result = str(next_func3(next_path, arg1, arg2))
        print(result)

        bot.send_message(user_id, result)

    elif current_login is None:
        # Проверка логина и пароля
        if user_id not in user_states:
            bot.send_message(user_id, "Начните с команды /start.")
            return

        # Проверяем текущее состояние пользователя
        if user_states[user_id] == "WAITING_FOR_LOGIN":
            login = text
            if login in AUTHORIZED_USERS:
                user_states[user_id] = "WAITING_FOR_PASSWORD"  # Переходим в состояние "ожидание пароля"
                user_logins[user_id] = login  # Сохраняем логин пользователя
                bot.send_message(user_id, "Введите ваш пароль:")
            else:
                bot.send_message(user_id, "Логин неверный. Попробуйте снова.")

        elif user_states[user_id] == "WAITING_FOR_PASSWORD":
            password = text
            current_login = user_logins[user_id]
            if password == AUTHORIZED_USERS[current_login]:
                user_states.pop(user_id, None)  # Убираем состояние пользователя
                user_logins.pop(user_id, None)  # Убираем логин
                # !!!!!Начинается основная часть

                markup = types.ReplyKeyboardMarkup()
                main_window(markup)  # Добавление кнопок в главное меню
                bot.send_message(user_id, f"Добро пожаловать, {current_login}! Вы успешно авторизованы.",
                                 reply_markup=markup)  # Отправка сообщения от бота
                bot.register_next_step_handler(message,
                                               main_click)  # Устанавливаем, чтобы следующей функцией вызваласть main_click(Она добавляет кнопки под сообщение с необходимыми действиями)
            else:
                bot.send_message(user_id, "Пароль неверный. Попробуйте снова.")
                user_states[user_id] = "WAITING_FOR_LOGIN"  # Возвращаемся к ожиданию логина

    next_func = None
    next_func3 = None
    next_path = None
    next_keys = None
    third_arg = None
    ch_prob = True

def main_window(markup):
    global current_login
    if current_login == 'Admin':
        btn1 = types.KeyboardButton('Сотрудники')
        btn2 = types.KeyboardButton('Инструкции')
        markup.row(btn1, btn2)
        btn3 = types.KeyboardButton('График ТО')
        btn4 = types.KeyboardButton('График настроек')
        markup.row(btn3, btn4)
        btn5 = types.KeyboardButton('Заявки')
        btn6 = types.KeyboardButton('Отчёты')
        markup.row(btn5, btn6)
        btn7 = types.KeyboardButton('Оборудование и узлы')
        btn8 = types.KeyboardButton('Несоответствия в работе узлов')
        markup.row(btn7, btn8)
        btn9 = types.KeyboardButton('История оборудований')
        markup.row(btn9)
    elif current_login == 'Repair-electric':
        btn1 = types.KeyboardButton('Сотрудники')
        btn2 = types.KeyboardButton('Инструкции')
        markup.row(btn1, btn2)
        btn3 = types.KeyboardButton('График ТО')
        btn4 = types.KeyboardButton('Заявки')
        markup.row(btn3, btn4)
        btn5 = types.KeyboardButton('Данные проведённых ТО')
        markup.row(btn5)
    elif current_login == 'Repair-mechanic':
        btn1 = types.KeyboardButton('Сотрудники')
        btn2 = types.KeyboardButton('Инструкции')
        markup.row(btn1, btn2)
        btn3 = types.KeyboardButton('График ТО')
        btn4 = types.KeyboardButton('Заявки')
        markup.row(btn3, btn4)
        btn5 = types.KeyboardButton('Данные проведённых ТО')
        markup.row(btn5)
    elif current_login == 'Operator':
        btn1 = types.KeyboardButton('Сотрудники')
        btn2 = types.KeyboardButton('Инструкции')
        markup.row(btn1, btn2)
        btn3 = types.KeyboardButton('График ТО')
        btn4 = types.KeyboardButton('График настройки оборудования')
        markup.row(btn3, btn4)
        btn5 = types.KeyboardButton('Заявки')
        btn6 = types.KeyboardButton('Данные проведённых ТО')
        markup.row(btn5, btn6)
        btn7 = types.KeyboardButton('Данные проведённых настроек')
        btn8 = types.KeyboardButton('Данные о неисправностях')
        markup.row(btn7, btn8)

def main_click(message):
    bot.register_next_step_handler(message, main_click)
    if current_login == 'Admin':
        if message.text == 'Сотрудники':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Добавить пользователя', callback_data='admin_empl_add')
            btn2 = types.InlineKeyboardButton('Удалить пользователя', callback_data='admin_empl_del')
            markup.row(btn1, btn2)
            btn3 = types.InlineKeyboardButton('Поиск', callback_data='empl_ser')
            btn4 = types.InlineKeyboardButton('Изменить данные пользователя', callback_data='admin_empl_change')
            markup.row(btn3, btn4)
            df = pd.read_csv("./Tables/Сотрудники.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Сотрудники", markup)

        elif message.text == 'Инструкции':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Настройка оборудования', callback_data='instr_equipment')
            btn2 = types.InlineKeyboardButton('ТО Узлов', callback_data='instr_TM')
            markup.row(btn1, btn2)
            btn3 = types.InlineKeyboardButton('Электрика', callback_data='instr_el')
            btn4 = types.InlineKeyboardButton('Механика', callback_data='instr_mec')
            markup.row(btn3, btn4)
            btn5 = types.InlineKeyboardButton('Поиск по ключевым словам', callback_data='instr_ser')
            markup.row(btn5)
            bot.send_message(message.chat.id, 'Выберите категорию инструкций: ', reply_markup=markup)

        elif message.text == 'График ТО':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Добавить график ТО', callback_data='admin_TM_add')
            btn2 = types.InlineKeyboardButton('Удалить график ТО', callback_data='admin_TM_del')
            markup.row(btn1, btn2)
            btn3 = types.InlineKeyboardButton('Изменить график ТО', callback_data='admin_TM_change')
            markup.row(btn3)
            df = pd.read_csv("./Tables/График ТО.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "График ТО", markup)

        elif message.text == 'График настроек':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Добавить график настроек', callback_data='admin_set_add')
            btn2 = types.InlineKeyboardButton('Удалить график настроек', callback_data='admin_set_del')
            markup.row(btn1, btn2)
            btn3 = types.InlineKeyboardButton('Изменить график настроек', callback_data='admin_set_change')
            markup.row(btn3)
            df = pd.read_csv("./Tables/График настроек.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "График настроек", markup)

        elif message.text == 'Заявки':
            markup = types.InlineKeyboardMarkup()
            df = pd.read_csv("./Tables/Заявки.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Заявки", markup)

        elif message.text == 'Отчёты':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('ТО "По графику"', callback_data='admin_report_sch')
            btn2 = types.InlineKeyboardButton('ТО "По наработке"', callback_data='admin_report_time')
            markup.row(btn1, btn2)
            btn3 = types.InlineKeyboardButton('Настройка оборудования', callback_data='admin_report_set')
            btn4 = types.InlineKeyboardButton('Неисправности', callback_data='admin_report_prob')
            markup.row(btn3, btn4)
            bot.send_message(message.chat.id, 'Вот Отчёты', reply_markup=markup)

        elif message.text == 'Оборудование и узлы':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Выбрать оборудование', callback_data='admin_equip_ch')  # Выбрать определенное оборудование и открыть список с его узлами
            markup.row(btn1)
            btn2 = types.InlineKeyboardButton('Добавить', callback_data='admin_equip_add')
            btn3 = types.InlineKeyboardButton('Удалить', callback_data='admin_equip_del')
            btn4 = types.InlineKeyboardButton('Изменить', callback_data='admin_equip_change')
            markup.row(btn2, btn3, btn4)
            df = pd.read_csv("./Tables/Список оборудований.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Список оборудований", markup)

        elif message.text == 'Несоответствия в работе узлов':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Выбрать оборудование', callback_data='prob_ch_equip')  # Выбрать определенное оборудование и открыть список с его узлами
            markup.row(btn1)
            df = pd.read_csv("./Tables/Список оборудований.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Список оборудований", markup)

        elif message.text == 'История оборудований':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Выбрать', callback_data='admin_hist_ch')  # Выбрать определенное оборудование и открыть список с его узлами
            markup.row(btn1)
            df = pd.read_csv("./Tables/Список оборудований.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Список оборудований", markup)

    if current_login == 'Repair-electric':
        if message.text == 'График ТО':
            markup = types.InlineKeyboardMarkup()
            df = pd.read_csv("./Tables/График ТО.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "График ТО", markup)
        elif message.text == 'Заявки':
            markup = types.InlineKeyboardMarkup()
            df = pd.read_csv("./Tables/Заявки.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Заявки", markup)
        elif message.text == 'Сотрудники':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Поиск', callback_data='empl_ser')
            markup.row(btn1)
            df = pd.read_csv("./Tables/Сотрудники.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Сотрудники", markup)
        elif message.text == 'Инструкции':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Настройка оборудования', callback_data='instr_equipment')
            btn2 = types.InlineKeyboardButton('ТО Узлов', callback_data='instr_TM')
            markup.row(btn1, btn2)
            btn3 = types.InlineKeyboardButton('Электрика', callback_data='instr_el')
            btn4 = types.InlineKeyboardButton('Механика', callback_data='instr_mec')
            markup.row(btn3, btn4)
            btn5 = types.InlineKeyboardButton('Поиск по ключевым словам', callback_data='instr_ser')
            markup.row(btn5)
            bot.send_message(message.chat.id, 'Выберите категорию инструкций:', reply_markup=markup)
        elif message.text == 'Данные проведённых ТО':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('ТО "По графику"', callback_data='report_sch')
            btn2 = types.InlineKeyboardButton('ТО "По наработке"', callback_data='report_time')
            markup.row(btn1, btn2)
            df = pd.read_csv("./Tables/Данные о проведённых ТО.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Данные проведённых ТО", markup)
        elif message.text == 'Несоответствия в работе узлов':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Выбрать оборудование', callback_data='prob_ch_equip')  # Выбрать определенное оборудование и открыть список с его узлами
            markup.row(btn1)
            df = pd.read_csv("./Tables/Список оборудований.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Список оборудований", markup)

    if current_login == 'Repair-mechanic':
        if message.text == 'График ТО':
            markup = types.InlineKeyboardMarkup()
            df = pd.read_csv("./Tables/График ТО.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "График ТО", markup)
        elif message.text == 'Заявки':
            markup = types.InlineKeyboardMarkup()
            df = pd.read_csv("./Tables/Заявки.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Заявки", markup)
        elif message.text == 'Сотрудники':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Поиск', callback_data='empl_ser')
            markup.row(btn1)
            df = pd.read_csv("./Tables/Сотрудники.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Сотрудники", markup)
        elif message.text == 'Инструкции':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Настройка оборудования', callback_data='instr_equipment')
            btn2 = types.InlineKeyboardButton('ТО Узлов', callback_data='instr_TM')
            markup.row(btn1, btn2)
            btn3 = types.InlineKeyboardButton('Электрика', callback_data='instr_el')
            btn4 = types.InlineKeyboardButton('Механика', callback_data='instr_mec')
            markup.row(btn3, btn4)
            btn5 = types.InlineKeyboardButton('Поиск по ключевым словам', callback_data='instr_ser')
            markup.row(btn5)
            bot.send_message(message.chat.id, 'Выберите категорию инструкций:', reply_markup=markup)
        elif message.text == 'Данные проведённых ТО':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('ТО "По графику"', callback_data='report_sch')
            btn2 = types.InlineKeyboardButton('ТО "По наработке"', callback_data='report_time')
            markup.row(btn1, btn2)
            df = pd.read_csv("./Tables/Данные о проведённых ТО.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Данные проведённых ТО", markup)
        elif message.text == 'Несоответствия в работе узлов':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Выбрать оборудование',
                                              callback_data='prob_ch_equip')  # Выбрать определенное оборудование и открыть список с его узлами
            markup.row(btn1)
            df = pd.read_csv("./Tables/Список оборудований.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Список оборудований", markup)


    if current_login == 'Operator':
        if message.text == 'График ТО':
            markup = types.InlineKeyboardMarkup()
            df = pd.read_csv("./Tables/График ТО.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "График ТО", markup)
        elif message.text == 'График настройки оборудования':
            markup = types.InlineKeyboardMarkup()
            df = pd.read_csv("./Tables/График настроек.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "График настройки оборудования", markup)
        elif message.text == 'Заявки':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Создать заявку', callback_data='request_new')
            markup.row(btn1)
            df = pd.read_csv("./Tables/Заявки.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Заявки", markup)
        elif message.text == 'Сотрудники':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Поиск', callback_data='empl_ser')
            markup.row(btn1)
            df = pd.read_csv("./Tables/Сотрудники.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Сотрудники", markup)
        elif message.text == 'Инструкции':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Настройка оборудования', callback_data='instr_equipment')
            btn2 = types.InlineKeyboardButton('ТО Узлов', callback_data='instr_TM')
            markup.row(btn1, btn2)
            btn3 = types.InlineKeyboardButton('Электрика', callback_data='instr_el')
            btn4 = types.InlineKeyboardButton('Механика', callback_data='instr_mec')
            markup.row(btn3, btn4)
            btn5 = types.InlineKeyboardButton('Поиск по ключевым словам', callback_data='instr_ser')
            markup.row(btn5)
            bot.send_message(message.chat.id, 'Выберите категорию инструкций:', reply_markup=markup)
        elif message.text == 'Данные проведённых ТО':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('ТО "По графику"', callback_data='report_sch')
            btn2 = types.InlineKeyboardButton('ТО "По наработке"', callback_data='report_time')
            markup.row(btn1, btn2)
            df = pd.read_csv("./Tables/Данные о проведённых ТО.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Данные проведённых ТО", markup)
        elif message.text == 'Данные проведённых настроек':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('ТО "По графику"', callback_data='set_sch')
            btn2 = types.InlineKeyboardButton('ТО "По наработке"', callback_data='set_time')
            markup.row(btn1, btn2)
            df = pd.read_csv("./Tables/Данные проведённых настроек.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Данные проведённых настроек", markup)
        elif message.text == 'Данные о неисправностях':
            markup = types.InlineKeyboardMarkup()
            df = pd.read_csv("./Tables/Данные о неисправностях.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Данные о неисправностях", markup)
        elif message.text == 'Несоответствия в работе узлов':
            markup = types.InlineKeyboardMarkup()
            btn1 = types.InlineKeyboardButton('Выбрать оборудование', callback_data='prob_ch_equip')  # Выбрать определенное оборудование и открыть список с его узлами
            markup.row(btn1)
            df = pd.read_csv("./Tables/Список оборудований.txt", sep=',', header=0, on_bad_lines='skip')
            send_table_as_image(message.chat.id, df, "Список оборудований", markup)

@bot.callback_query_handler(
    func=lambda call: call.data.startswith(('admin_search_', 'admin_keywords_', 'admin_add_', 'admin_delete_')))
def third_level_buttons(call):
    bot.register_next_step_handler(call.message, handle_message)
    global next_path
    global next_func
    global next_func3
    global next_keys
    global third_arg

    login, action, category = call.data.split('_')
    func = login + "_" + action

    next_path = f"./Tables/Инструкции/{category}.txt"
    next_keys = keys_instr
    # Инструкции
    if func == 'admin_search':
        bot.send_message(call.message.chat.id, "Введите название инструкции для поиска:")
        next_func3 = search_row_in_table
        third_arg = 2
    elif func == 'admin_keywords':
        bot.send_message(call.message.chat.id, "Введите ключевое слово для поиска инструкций:")
        next_func = search_in_instr_keys
    elif func == 'admin_add':
        bot.send_message(call.message.chat.id, "Введите название новой инструкции:")
        next_func = add_row_to_table
    elif func == 'admin_delete':
        bot.send_message(call.message.chat.id, "Введите название инструкции для удаления:")
        next_func = delete_row_from_table

@bot.callback_query_handler(func=lambda call: True)
def inline_buttons(call):
    bot.register_next_step_handler(call.message, handle_message)
    global next_func
    global next_func3
    global next_path
    global next_keys
    global third_arg
    global ch_prob
    global tm_or_narabotka_or_set
    # Сотрудники
    if call.data == 'admin_empl_add':
        bot.send_message(call.from_user.id, 'Введите через запятую данные о пользователе')
        next_func = add_row_to_table
        next_path = "./Tables/Сотрудники.txt"
        next_keys = keys_empl
    elif call.data == 'admin_empl_del':
        bot.send_message(call.from_user.id, 'Введите идентификатор сотрудника')
        next_func = delete_row_from_table
        next_path = "./Tables/Сотрудники.txt"
        next_keys = keys_empl
    elif call.data == 'empl_ser':
        bot.send_message(call.from_user.id, 'Напишите через запятую значение ячейки и номер столбца для поиска')
        next_func3 = search_row_in_table
        next_path = "./Tables/Сотрудники.txt"
        next_keys = keys_empl
    elif call.data == 'admin_empl_change':
        bot.send_message(call.from_user.id, 'Введите через запятую все данные о пользователе, которого хотите поменять')
        next_func = change_row_in_table
        next_path = "./Tables/Сотрудники.txt"
        next_keys = keys_empl

    # Инструкции
    elif call.data == 'instr_equipment':
        show_instructions(call.message, 'Настройка оборудования')
    elif call.data == 'instr_TM':
        show_instructions(call.message, 'ТО Узлов')
    elif call.data == 'instr_el':
        show_instructions(call.message, 'Электрика')
    elif call.data == 'instr_mec':
        show_instructions(call.message, 'Механика')
    elif call.data == 'instr_ser':
        bot.send_message(call.message.chat.id, "Введите ключевое слово для поиска инструкций:")
        next_func = search_in_all_intsr_keys
        next_path = "./Tables/Инструкции"

    # График ТО
    elif call.data == 'admin_TM_add':
        bot.send_message(call.from_user.id, 'Введите через запятую новый график ТО')
        next_func = add_schedule
        next_path = "./Tables/График ТО.txt"
        next_keys = keys_TM
    elif call.data == 'admin_TM_del':
        bot.send_message(call.from_user.id, 'Введите номер графика')
        next_func = delete_schedule
        next_path = "./Tables/График ТО.txt"
        next_keys = keys_TM
    elif call.data == 'admin_TM_change':
        bot.send_message(call.from_user.id, 'Введите через запятую новые данные графика, который хотите поменять')
        next_func = change_schedule
        next_path = "./Tables/График ТО.txt"
        next_keys = keys_TM

    # График настроек
    elif call.data == 'admin_set_add':
        bot.send_message(call.from_user.id, 'Введите через запятую новый график настроек')
        next_func = add_schedule
        next_path = "./Tables/График настроек.txt"
        next_keys = keys_set
    elif call.data == 'admin_set_del':
        bot.send_message(call.from_user.id, 'Введите номер графика')
        next_func = delete_schedule
        next_path = "./Tables/График настроек.txt"
        next_keys = keys_set
    elif call.data == 'admin_set_change':
        bot.send_message(call.from_user.id, 'Введите через запятую новые данные графика, который хотите поменять')
        next_func = change_schedule
        next_path = "./Tables/График настроек.txt"
        next_keys = keys_set

    # По кнопке "Выполнил"
    elif call.data == 'details':
        if tm_or_narabotka_or_set == "tm":
            next_keys = keys_TM
            add_row_to_table("./Tables/Отчёты/ТО По графику.txt", last_vvod)
            next_keys = keys_events_TM
            add_row_to_table("./Tables/Данные о проведённых ТО.txt", last_vvod)
            bot.send_message(call.from_user.id, 'Данные о ТО отправлены в отчёт')
        elif tm_or_narabotka_or_set == "narabotka":
            next_keys = keys_TM
            add_row_to_table("./Tables/Отчёты/ТО По наработке.txt", last_vvod)
            next_keys = keys_events_TM
            add_row_to_table("./Tables/Данные о проведённых ТО.txt", last_vvod)
            bot.send_message(call.from_user.id, 'Данные о ТО отправлены в отчёт')
        elif tm_or_narabotka_or_set == "set":
            next_keys = keys_set
            add_row_to_table("./Tables/Отчёты/Настройка оборудования.txt", last_vvod)
            next_keys = keys_events_set
            add_row_to_table("./Tables/Данные проведённых настроек.txt", last_vvod)
            bot.send_message(call.from_user.id, 'Данные о настройке отправлены в отчёт')

        next_keys = None

    # Заявки
    elif call.data == 'request_new':
        bot.send_message(call.from_user.id, 'Введите через запятую новую заявку')
        next_func = add_row_to_table
        next_path = "./Tables/Заявки.txt"
        next_keys = keys_bid

    # Отчёты
    elif call.data == 'admin_report_sch':
        markup = types.InlineKeyboardMarkup()
        df = pd.read_csv("./Tables/Отчёты/ТО по Графику.txt", sep=',', header=0, on_bad_lines='skip')
        send_table_as_image(call.message.chat.id, df, 'Отчёт "ТО по Графику"', markup)
    elif call.data == 'admin_report_time':
        markup = types.InlineKeyboardMarkup()
        df = pd.read_csv("./Tables/Отчёты/ТО по Наработке.txt", sep=',', header=0, on_bad_lines='skip')
        send_table_as_image(call.message.chat.id, df, 'Отчёт "ТО по Наработке"', markup)
    elif call.data == 'admin_report_set':
        markup = types.InlineKeyboardMarkup()
        df = pd.read_csv("./Tables/Отчёты/Настройка оборудования.txt", sep=',', header=0, on_bad_lines='skip')
        send_table_as_image(call.message.chat.id, df, 'Отчёт "Настройка оборудования"', markup)
    elif call.data == 'admin_report_prob':
        markup = types.InlineKeyboardMarkup()
        df = pd.read_csv("./Tables/Отчёты/Неисправности.txt", sep=',', header=0, on_bad_lines='skip')
        send_table_as_image(call.message.chat.id, df, 'Отчёт "Неисправности"', markup)

    # Оборудование и узлы
    elif call.data == 'admin_equip_ch':
        bot.send_message(call.from_user.id, 'Введите номер оборудования, которое хотите выбрать')
        next_func = choose_equip
        ch_prob = False
    elif call.data == 'admin_knot_add':
        bot.send_message(call.from_user.id, 'Введите через запятую данные о новом узле')
        next_func = add_row_to_table
        next_path = "./Tables/Список узлов.txt"
        next_keys = keys_knot
    elif call.data == 'admin_knot_del':
        bot.send_message(call.from_user.id, 'Введите номер узла')
        next_func = delete_row_from_table
        next_path = "./Tables/Список узлов.txt"
        next_keys = keys_knot
    elif call.data == 'admin_knot_change':
        bot.send_message(call.from_user.id, 'Введите через запятую новые данные об узле, котор хотите поменять')
        next_func = change_row_in_table
        next_path = "./Tables/Список узлов.txt"
        next_keys = keys_knot
    elif call.data == 'admin_equip_add':
        bot.send_message(call.from_user.id, 'Введите через запятую данные о новом оборудовании')
        next_func = add_row_to_table
        next_path = "./Tables/Список оборудований.txt"
        next_keys = keys_equip
    elif call.data == 'admin_equip_del':
        bot.send_message(call.from_user.id, 'Введите номер оборудования')
        next_func = delete_row_from_table
        next_path = "./Tables/Список оборудований.txt"
        next_keys = keys_equip
    elif call.data == 'admin_equip_change':
        bot.send_message(call.from_user.id, 'Введите через запятую новые данные об оборудовании, которое хотите поменять')
        next_func = change_row_in_table
        next_path = "./Tables/Список оборудований.txt"
        next_keys = keys_equip

    # Возможные неисправности
    elif call.data == 'prob_ch_equip':
        bot.send_message(call.from_user.id, 'Введите номер оборудования, которое хотите выбрать')
        next_func = choose_equip
    elif call.data == 'prob_ch_knot':
        bot.send_message(call.from_user.id, 'Введите номер узла, который хотите выбрать')
        next_func = choose_knot_prob
    elif call.data == 'admin_prob_add':
        bot.send_message(call.from_user.id, 'Введите через запятую данные о новой истории')
        next_func = add_row_to_table
        next_path = "./Tables/Возможные неисправности.txt"
        next_keys = keys_vozm_neispr
    elif call.data == 'admin_prob_del':
        bot.send_message(call.from_user.id, 'Введите номер оборудования')
        next_func = delete_row_from_table
        next_path = "./Tables/Возможные неисправности.txt"
        next_keys = keys_vozm_neispr
    elif call.data == 'admin_prob_change':
        bot.send_message(call.from_user.id, 'Введите через запятую новые данные об оборудовании, которое хотите поменять')
        next_func = change_row_in_table
        next_path = "./Tables/Возможные неисправности.txt"
        next_keys = keys_vozm_neispr

    # История оборудований
    elif call.data == 'admin_hist_ch':
        bot.send_message(call.from_user.id, 'Введите номер оборудования, историю которого хотите выбрать')
        next_func = search_row_in_table
        next_path = "./Tables/История оборудований.txt"
        third_arg = 5

def show_instructions(message, category):
    markup_t = types.InlineKeyboardMarkup()
    df = pd.read_csv(f"./Tables/Инструкции/{category}.txt", sep=',', header=0, on_bad_lines='skip')
    send_table_as_image(message.chat.id, df, 'Неисправности', markup_t)
    markup = types.InlineKeyboardMarkup()
    if current_login == "Admin":
        btn1 = types.InlineKeyboardButton('Поиск', callback_data=f'admin_search_{category}')
        btn2 = types.InlineKeyboardButton('Поиск по ключевым словам', callback_data=f'admin_keywords_{category}')
        markup.row(btn1, btn2)
        btn3 = types.InlineKeyboardButton('Добавить', callback_data=f'admin_add_{category}')
        btn4 = types.InlineKeyboardButton('Удалить', callback_data=f'admin_delete_{category}')
        markup.row(btn3, btn4)
    else:
        btn1 = types.InlineKeyboardButton('Поиск', callback_data=f'admin_search_{category}')
        btn2 = types.InlineKeyboardButton('Поиск по ключевым словам', callback_data=f'admin_keywords_{category}')
        markup.row(btn1, btn2)
    bot.send_message(message.chat.id, 'Выберите действие:', reply_markup=markup)

bot.polling(none_stop=True)

# @bot.callback_query_handler(func=lambda callback: True)
# def callback_message(callback):
# Пока всё это не нужно
#    if callback.data == 'delete':
#        bot.delete_message(callback.message.chat.id, callback.message.message_id - 1)
#    elif callback.data == 'edit':
#        bot.edit_message_text('Edit text', callback.message.chat.id, callback.message.message_id)

"""
@bot.message_handler(commands=['initdatabase'])
def main(message):
    print("Инициализация базы данных...")
    initialize_database()
    print("База данных готова!")
    bot.send_message(message.chat.id, '<b>База данных</b> <em><u>готова!</u></em>', parse_mode = 'html')


@bot.message_handler()
def info(message):
    if message.text.lower() == 'привет':
        bot.send_message(message.chat.id, f'Привет, {message.from_user.first_name} {message.from_user.last_name}!')
    elif message.text.lower() == 'id':
        bot.reply_to(message, f'ID: {message.from_user.id}')

@bot.message_handler(content_types=['photo'])
def get_photo(message):
    markup = types.InlineKeyboardMarkup()
    btn1 = types.InlineKeyboardButton('Перейти на сайт', url='https://google.com')
    markup.row(btn1)
    btn2 = types.InlineKeyboardButton('Удалить фото', callback_data='delete')
    btn3 = types.InlineKeyboardButton('Изменить текст', callback_data='edit')
    markup.row(btn2, btn3)
    bot.reply_to(message, 'Какое красивое фото!', reply_markup=markup)
"""