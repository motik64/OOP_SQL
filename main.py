import vk_api
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from vk_api.bot_longpoll import VkBotEventType, VkBotLongPoll
from vk_api.keyboard import VkKeyboard, VkKeyboardColor
from vk_api.utils import get_random_id

from PERSONAL_DATA import VK_TOKEN, GROUP_ID
from data import db_sessions
from data.task import Task
from data.user import User

HELP_TEXT = (
    "Доступные команды:\n"
    "старт — приветствие\n"
    "помощь — этот список\n"
    "добавить Подготовить доклад — добавить задачу\n"
    "задачи — показать мои задачи\n"
    "выполнить 1 — отметить задачу №1 выполненной\n"
    "удалить 1 — удалить задачу №1\n"
    "статистика — сколько задач всего, выполнено и осталось\n"
    "отмена — отменить ввод текста задачи"
)
NOT_FOUND_TEXT = "Задача не найдена или номер некорректен."

vk_session = vk_api.VkApi(token=VK_TOKEN)
vk = vk_session.get_api()
longpoll = VkBotLongPoll(vk_session, int(GROUP_ID))


def get_keyboard():
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button("Добавить", color=VkKeyboardColor.POSITIVE)
    keyboard.add_button("Задачи", color=VkKeyboardColor.PRIMARY)
    keyboard.add_button("Помощь", color=VkKeyboardColor.SECONDARY)
    return keyboard.get_keyboard()


KEYBOARD = get_keyboard()


def send_message(peer_id, text):
    vk.messages.send(peer_id=peer_id, message=text,
                     random_id=get_random_id(), keyboard=KEYBOARD)


def get_user(session, vk_id):
    user = session.scalars(select(User).where(User.vk_id == vk_id)).first()
    if not user:
        user = User(vk_id=vk_id, state="")
        session.add(user)
        session.commit()
    return user


def find_task(session, user, number):
    if number.isdigit():
        return session.scalars(
            select(Task).where(Task.id == int(number), Task.user_id == user.id)
        ).first()


def add_task(session, user, text):
    if not text:
        return "Текст задачи не может быть пустым."
    task = Task(text=text, user=user)
    user.state = ""
    session.add(task)
    session.commit()
    return f"Задача №{task.id} добавлена."


def show_tasks(user):
    if not user.tasks:
        return "У тебя пока нет задач."
    lines = []
    for task in user.tasks:
        mark = "x" if task.is_done else " "
        lines.append(f"{task.id}. [{mark}] {task.text}")
    return "\n".join(lines)


def complete_task(session, user, number):
    task = find_task(session, user, number)
    if not task:
        return NOT_FOUND_TEXT
    task.is_done = True
    session.commit()
    return f"Задача №{task.id} выполнена."


def delete_task(session, user, number):
    task = find_task(session, user, number)
    if not task:
        return NOT_FOUND_TEXT
    task_id = task.id
    session.delete(task)
    session.commit()
    return f"Задача №{task_id} удалена."


def show_stats(session, user):
    total = session.scalar(
        select(func.count(Task.id)).where(Task.user_id == user.id))
    done = session.scalar(
        select(func.count(Task.id)).where(Task.user_id == user.id, Task.is_done.is_(True)))
    return f"Всего задач: {total}\nВыполнено: {done}\nНе выполнено: {total - done}"


def handle_message(session, vk_id, text):
    user = get_user(session, vk_id)
    parts = text.split(maxsplit=1)
    command = parts[0].lower() if parts else ""
    arg = parts[1] if len(parts) > 1 else ""

    if user.state == "adding":
        if command == "отмена":
            user.state = ""
            session.commit()
            return "Ввод задачи отменён."
        return add_task(session, user, text)

    if command == "старт":
        return "Привет! Я бот для хранения задач. Напиши «помощь»."
    if command == "помощь":
        return HELP_TEXT
    if command == "добавить":
        if arg:
            return add_task(session, user, arg)
        user.state = "adding"
        session.commit()
        return "Напиши текст задачи следующим сообщением (или «отмена»)."
    if command == "задачи":
        return show_tasks(user)
    if command == "выполнить":
        return complete_task(session, user, arg)
    if command == "удалить":
        return delete_task(session, user, arg)
    if command == "статистика":
        return show_stats(session, user)
    if command == "отмена":
        return "Нечего отменять."
    return "Не понял команду. Напиши «помощь»."


def main():
    db_sessions.Base.metadata.create_all(db_sessions.engine)
    print("Бот запущен")

    for event in longpoll.listen():
        if event.type != VkBotEventType.MESSAGE_NEW:
            continue

        message = event.object.message
        user_id = message["from_id"]
        peer_id = message["peer_id"]

        if peer_id != user_id:
            send_message(peer_id, "Личные задачи доступны только в личных сообщениях.")
            continue

        with db_sessions.Session() as session:
            try:
                reply = handle_message(session, user_id, message["text"])
            except SQLAlchemyError:
                session.rollback()
                reply = "Не удалось сохранить изменения, попробуй ещё раз."

        send_message(peer_id, reply)


if __name__ == "__main__":
    main()