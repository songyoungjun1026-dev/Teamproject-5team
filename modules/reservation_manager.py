"""예약 및 중복 방지 처리 (윤완 담당)"""
from datetime import date

from data_manager import load, save, find, BOOKS_FILE, LENDS_FILE, RESERVES_FILE
from user_manager import get_user


def is_borrowing(user_id, book_id):
    """이 회원이 이 책을 지금 빌리고 있으면 True"""
    for lend in load(LENDS_FILE):
        if lend["user_id"] == user_id and lend["book_id"] == book_id and lend["state"] == "대출중":
            return True
    return False


def waiting_list(book_id):
    """이 책을 예약하고 기다리는 사람들 (먼저 예약한 순서)"""
    result = []
    for r in load(RESERVES_FILE):
        if r["book_id"] == book_id and r["state"] == "예약중":
            result.append(r)
    return result


def my_order(book_id, user_id):
    """대기 목록에서 내 순번 (1번부터), 예약 안 했으면 0"""
    order = 0
    for r in waiting_list(book_id):
        order = order + 1
        if r["user_id"] == user_id:
            return order
    return 0


def next_reserve_id(reserves):
    """새 예약번호 만들기 (r001, r002 ...)"""
    biggest = 0
    for r in reserves:
        number = int(r["reserve_id"][1:])
        if number > biggest:
            biggest = number
    return "r" + str(biggest + 1).zfill(3)


def can_lend(book, user_id):
    """대출해도 되는지 확인 → (True/False, 메시지)"""
    if is_borrowing(user_id, book["book_id"]):
        return False, "이미 대출 중인 도서입니다."

    stock = book["available_quantity"]
    if stock <= 0:
        return False, "재고가 없습니다. 예약을 이용해 주세요."

    order = my_order(book["book_id"], user_id)

    # 예약한 사람: 내 순번이 남은 재고 수 안에 들어야 함
    if order > 0:
        if order <= stock:
            return True, ""
        return False, "앞 순번 예약자가 먼저 대출해야 합니다."

    # 예약 안 한 사람: 재고가 예약자 수보다 많아야 함
    if stock > len(waiting_list(book["book_id"])):
        return True, ""
    return False, "예약자가 먼저 대출해야 합니다."


def mark_lent(user_id, book_id):
    """예약자가 책을 빌리면 예약 상태를 '대출완료'로 바꾼다"""
    reserves = load(RESERVES_FILE)
    for r in reserves:
        if r["user_id"] == user_id and r["book_id"] == book_id and r["state"] == "예약중":
            r["state"] = "대출완료"
            break
    save(RESERVES_FILE, reserves)


def notify_next(book_id):
    """반납 후 다음 예약자 아이디를 돌려준다 (없으면 None)"""
    queue = waiting_list(book_id)
    if len(queue) > 0:
        print("[알림] 다음 예약자:", queue[0]["user_id"])
        return queue[0]["user_id"]
    return None


def reserve_book_gui(user_id, book_id):
    """도서 예약 → (True/False, 메시지)"""
    if not get_user(user_id):
        return False, "존재하지 않는 회원입니다."

    book = find(load(BOOKS_FILE), "book_id", book_id)
    if book is None:
        return False, "존재하지 않는 도서입니다."
    # 남은 책이 기다리는 사람 수보다 많으면 예약 없이 바로 빌릴 수 있음
    if book["available_quantity"] > len(waiting_list(book_id)):
        return False, "재고가 있어 바로 대출할 수 있습니다."
    if my_order(book_id, user_id) > 0:
        return False, "이미 예약한 도서입니다."

    reserves = load(RESERVES_FILE)
    reserve_id = next_reserve_id(reserves)
    reserves.append({
        "reserve_id": reserve_id,
        "book_id": book_id,
        "user_id": user_id,
        "reserve_date": str(date.today()),
        "state": "예약중"
    })
    save(RESERVES_FILE, reserves)

    order = my_order(book_id, user_id)
    return True, "예약 완료!\n예약번호: " + reserve_id + "\n대기 순번: " + str(order) + "번"


def get_my_reservations_gui(user_id):
    """내 예약 목록 → ["r001 - 책 제목 / 대기 1번", ...]"""
    books = load(BOOKS_FILE)
    result = []

    for r in load(RESERVES_FILE):
        if r["user_id"] == user_id and r["state"] == "예약중":
            book = find(books, "book_id", r["book_id"])
            if book is None:
                title = "도서 정보 없음"
            else:
                title = book["title"]
            order = my_order(r["book_id"], user_id)
            result.append(r["reserve_id"] + " - " + title + " / 대기 " + str(order) + "번")

    return result


def cancel_reservation_gui(user_id, reserve_id):
    """예약 취소 → (True/False, 메시지)"""
    reserves = load(RESERVES_FILE)

    for r in reserves:
        if r["user_id"] == user_id and r["reserve_id"] == reserve_id and r["state"] == "예약중":
            r["state"] = "취소"
            save(RESERVES_FILE, reserves)
            return True, "예약이 취소되었습니다."

    return False, "예약번호가 잘못되었거나 예약 내역이 없습니다."


# ---------- 콘솔(글자 화면)용 ----------

def reserve_book():
    user_id = input("유저 아이디: ").strip()
    book_id = input("예약할 도서번호: ").strip()
    ok, msg = reserve_book_gui(user_id, book_id)
    print(msg)


def show_my_reservations():
    user_id = input("유저 아이디: ").strip()
    result = get_my_reservations_gui(user_id)
    if len(result) == 0:
        print("예약 중인 도서가 없습니다.")
    for line in result:
        print(line)


def cancel_reservation():
    user_id = input("유저 아이디: ").strip()
    result = get_my_reservations_gui(user_id)
    if len(result) == 0:
        print("예약 중인 도서가 없습니다.")
        return
    for line in result:
        print(line)
    reserve_id = input("취소할 예약번호: ").strip()
    ok, msg = cancel_reservation_gui(user_id, reserve_id)
    print(msg)