"""대출 / 반납 (담당: 송영준)"""
from datetime import date, timedelta

from data_manager import load, save, find, BOOKS_FILE, LENDS_FILE
from user_manager import get_user
from reservation_manager import can_lend, mark_lent, notify_next

LOAN_DAYS = 14   # 대출 기간(일)
MAX_LOANS = 3    # 한 사람이 동시에 빌릴 수 있는 최대 권수


def active_lends(lends, user_id):
    """이 회원이 지금 빌리고 있는 대출 기록 목록"""
    result = []
    for lend in lends:
        if lend["user_id"] == user_id and lend["state"] == "대출중":
            result.append(lend)
    return result


def next_lend_id(lends):
    """새 대출번호 만들기 (l001, l002, l003 ...)"""
    biggest = 0
    for lend in lends:
        number = lend["lend_id"][1:]          # 맨 앞 글자를 빼고 숫자 부분만
        if number.isdigit() and int(number) > biggest:
            biggest = int(number)
    return "l" + str(biggest + 1).zfill(3)    # 5 → "l005"


def lend_gui(user_id, book_id):
    """도서 대출 → (성공 여부, 메시지)"""
    books = load(BOOKS_FILE)
    lends = load(LENDS_FILE)

    if len(active_lends(lends, user_id)) >= MAX_LOANS:
        return False, "최대 " + str(MAX_LOANS) + "권까지만 대출할 수 있습니다."

    book = find(books, "book_id", book_id)
    if book is None:
        return False, "존재하지 않는 도서입니다."

    ok, msg = can_lend(book, user_id)        # 중복 대출, 재고, 예약 순번 확인
    if not ok:
        return False, msg

    today = date.today()
    due = today + timedelta(days=LOAN_DAYS)  # 반납 예정일 = 오늘 + 14일
    lend_id = next_lend_id(lends)

    lends.append({
        "lend_id": lend_id,
        "book_id": book_id,
        "user_id": user_id,
        "lend_date": str(today),
        "due_date": str(due),
        "return_date": None,
        "state": "대출중"
    })
    book["available_quantity"] = book["available_quantity"] - 1

    save(LENDS_FILE, lends)
    save(BOOKS_FILE, books)
    mark_lent(user_id, book_id)              # 예약자였다면 예약 상태 변경

    return True, book["title"] + " 대출 완료!\n대출번호: " + lend_id + "\n반납 예정일: " + str(due)


def return_gui(user_id, lend_id):
    """도서 반납 → (성공 여부, 메시지)"""
    books = load(BOOKS_FILE)
    lends = load(LENDS_FILE)

    lend = find(active_lends(lends, user_id), "lend_id", lend_id)
    if lend is None:
        return False, "잘못된 대출번호입니다."

    book = find(books, "book_id", lend["book_id"])
    if book is None:
        return False, "도서 정보를 찾을 수 없습니다."

    today = str(date.today())
    lend["return_date"] = today
    lend["state"] = "반납완료"
    book["available_quantity"] = book["available_quantity"] + 1

    save(LENDS_FILE, lends)
    save(BOOKS_FILE, books)

    msg = book["title"] + " 반납 완료!"
    if lend["due_date"] < today:
        msg = msg + "\n(반납 예정일이 지난 연체 반납입니다.)"

    next_user = notify_next(lend["book_id"])
    if next_user is not None:
        msg = msg + "\n[알림] 다음 예약자: " + next_user

    return True, msg


def my_lend_list(user_id):
    """내 대출 목록 → ["l001 - 책 제목 / 반납 예정일: 2026-12-15", ...]"""
    books = load(BOOKS_FILE)
    today = str(date.today())
    result = []

    for lend in active_lends(load(LENDS_FILE), user_id):
        book = find(books, "book_id", lend["book_id"])
        if book is None:
            title = "도서 정보 없음"
        else:
            title = book["title"]

        line = lend["lend_id"] + " - " + title + " / 반납 예정일: " + lend["due_date"]
        if lend["due_date"] < today:
            line = line + " (연체!)"
        result.append(line)

    return result


# ---------- 콘솔(글자 화면)용 ----------

def lend_book():
    user_id = input("유저 아이디: ").strip()
    if not get_user(user_id):
        print("없는 유저입니다.")
        return
    book_id = input("도서번호 (예: b001): ").strip()
    ok, msg = lend_gui(user_id, book_id)
    print(msg)


def show_my_lends():
    user_id = input("유저 아이디: ").strip()
    result = my_lend_list(user_id)
    if len(result) == 0:
        print("대출 중인 도서가 없습니다.")
    for line in result:
        print(line)


def return_book():
    user_id = input("유저 아이디: ").strip()
    result = my_lend_list(user_id)
    if len(result) == 0:
        print("반납할 도서가 없습니다.")
        return
    for line in result:
        print(line)
    lend_id = input("반납할 대출번호 (예: l001): ").strip()
    ok, msg = return_gui(user_id, lend_id)
    print(msg)
