
"""예약 및 중복 방지 처리(윤완 담당)"""

from datetime import date

from data_manager import (
    load, save, find,
    BOOKS_FILE, LENDS_FILE, RESERVES_FILE
)
from user_manager import get_user


# 예약번호 만들기
def next_reserve_id(reserves):
    number = 1

    for r in reserves:
        reserve_id = r["reserve_id"]

        if reserve_id.startswith("r"):
            n = int(reserve_id[1:])

            if n >= number:
                number = n + 1

    return f"r{number:03d}"


# 이미 대출 중인지 확인
def is_borrowing(user_id, book_id):
    lends = load(LENDS_FILE)

    for lend in lends:
        if (
            lend["user_id"] == user_id
            and lend["book_id"] == book_id
            and lend["state"] == "대출중"
        ):
            return True

    return False


# 해당 책의 예약 목록
def waiting_list(book_id):
    reserves = load(RESERVES_FILE)
    result = []

    for r in reserves:
        if r["book_id"] == book_id and r["state"] == "예약중":
            result.append(r)

    return result


# 대출 가능한지 확인
def can_lend(book, user_id):
    book_id = book["book_id"]

    if is_borrowing(user_id, book_id):
        return False, "이미 대출 중인 도서입니다."

    available = book.get("available_quantity", 0)

    if available <= 0:
        return False, "재고가 없습니다. 예약을 이용해 주세요."

    queue = waiting_list(book_id)

    # 예약자가 먼저 대출
    for r in queue:
        if r["user_id"] == user_id:
            return True, ""

    if available > len(queue):
        return True, ""

    return False, "예약자가 먼저 대출해야 합니다."


# 대출하면 예약 상태 변경
def mark_lent(user_id, book_id):
    reserves = load(RESERVES_FILE)

    for r in reserves:
        if (
            r["user_id"] == user_id
            and r["book_id"] == book_id
            and r["state"] == "예약중"
        ):
            r["state"] = "대출완료"
            break

    save(RESERVES_FILE, reserves)


# 반납 후 다음 예약자 안내
def notify_next(book_id):
    queue = waiting_list(book_id)

    if len(queue) > 0:
        print(
            "[알림] 다음 예약자:",
            queue[0]["user_id"]
        )


# =========================
# 도서 예약
# =========================

def reserve_book_gui(user_id, book_id):
    books = load(BOOKS_FILE)
    reserves = load(RESERVES_FILE)

    # 회원 확인
    if not get_user(user_id):
        return False, "존재하지 않는 회원입니다."

    # 도서 확인
    book = find(books, "book_id", book_id)

    if book is None:
        return False, "존재하지 않는 도서입니다."

    # 이미 대출 중인지 확인
    if is_borrowing(user_id, book_id):
        return False, "이미 대출 중인 도서입니다."

    # 재고 확인
    if book["available_quantity"] > 0:
        return False, "재고가 있어 바로 대출할 수 있습니다."

    # 중복 예약 확인
    for r in reserves:
        if (
            r["user_id"] == user_id
            and r["book_id"] == book_id
            and r["state"] == "예약중"
        ):
            return False, "이미 예약한 도서입니다."

    # 예약 저장
    reserve_id = next_reserve_id(reserves)

    reserves.append({
        "reserve_id": reserve_id,
        "book_id": book_id,
        "user_id": user_id,
        "reserve_date": str(date.today()),
        "state": "예약중"
    })

    save(RESERVES_FILE, reserves)

    # 대기 순번 계산
    queue = waiting_list(book_id)
    order = len(queue)

    return True, f"예약 완료!\n예약번호: {reserve_id}\n대기 순번: {order}번"


# =========================
# 내 예약 목록
# =========================

def get_my_reservations_gui(user_id):
    books = load(BOOKS_FILE)
    reserves = load(RESERVES_FILE)

    result = []

    for r in reserves:
        if r["user_id"] == user_id and r["state"] == "예약중":

            book = find(books, "book_id", r["book_id"])

            if book:
                title = book["title"]
            else:
                title = "도서 정보 없음"

            queue = waiting_list(r["book_id"])
            order = 0

            for item in queue:
                order += 1

                if item["reserve_id"] == r["reserve_id"]:
                    break

            result.append(
                f"{r['reserve_id']} - {title} / 대기 {order}번"
            )

    return result


# =========================
# 예약 취소
# =========================

def cancel_reservation_gui(user_id, reserve_id):
    reserves = load(RESERVES_FILE)

    for r in reserves:
        if (
            r["user_id"] == user_id
            and r["reserve_id"] == reserve_id
            and r["state"] == "예약중"
        ):
            r["state"] = "취소"
            save(RESERVES_FILE, reserves)

            return True, "예약이 취소되었습니다."

    return False, "예약번호가 잘못되었거나 예약 내역이 없습니다."


# =========================
# 기존 콘솔 기능
# =========================

def reserve_book():
    user_id = input("유저 아이디: ").strip()
    book_id = input("예약할 도서번호: ").strip()

    ok, msg = reserve_book_gui(user_id, book_id)
    print(msg)


def show_my_reservations():
    user_id = input("유저 아이디: ").strip()

    if not get_user(user_id):
        print("없는 유저입니다.")
        return

    result = get_my_reservations_gui(user_id)

    if not result:
        print("예약 중인 도서가 없습니다.")
        return

    for item in result:
        print(item)


def cancel_reservation():
    user_id = input("유저 아이디: ").strip()

    if not get_user(user_id):
        print("없는 유저입니다.")
        return

    result = get_my_reservations_gui(user_id)

    if not result:
        print("예약 중인 도서가 없습니다.")
        return

    for item in result:
        print(item)

    reserve_id = input("취소할 예약번호: ").strip()

    ok, msg = cancel_reservation_gui(user_id, reserve_id)
    print(msg)
