"""예약 및 중복 방지 처리 (윤완 담당)"""

from datetime import date

from data_manager import load, save, find, BOOKS_FILE, LENDS_FILE, RESERVES_FILE
from user_manager import get_user


# ---------- 도우미 함수 ----------

def is_borrowing(user_id, book_id):
    """이 회원이 이 책을 지금 빌리고 있는지"""
    for l in load(LENDS_FILE):
        if l["user_id"] == user_id and l["book_id"] == book_id and l["state"] == "대출중":
            return True
    return False


def waiting_list(book_id):
    """이 책을 예약하고 기다리는 목록 (먼저 예약한 순서)"""
    return [r for r in load(RESERVES_FILE)
            if r["book_id"] == book_id and r["state"] == "예약중"]


def next_reserve_id(reserves):
    """r001, r002 ... 형식의 새 예약번호"""
    numbers = [int(r["reserve_id"][1:]) for r in reserves]
    return f"r{max(numbers, default=0) + 1:03d}"


# ---------- 대출 / 반납 담당 코드에서 쓰는 함수 ----------

def can_lend(book, user_id):
    """대출해도 되는지 확인 → (True/False, 메시지)"""
    if is_borrowing(user_id, book["book_id"]):
        return False, "이미 대출 중인 도서입니다."

    stock = book.get("available_quantity", 0)
    if stock <= 0:
        return False, "재고가 없습니다. 예약을 이용해 주세요."

    queue = [r["user_id"] for r in waiting_list(book["book_id"])]

    # 예약자: 내 순번이 남은 재고 안에 들어야 대출 가능
    if user_id in queue:
        if queue.index(user_id) < stock:
            return True, ""
        return False, "앞 순번 예약자가 먼저 대출해야 합니다."

    # 예약 안 한 사람: 예약자 수보다 재고가 많아야 대출 가능
    if stock > len(queue):
        return True, ""
    return False, "예약자가 먼저 대출해야 합니다."


def mark_lent(user_id, book_id):
    """예약자가 책을 빌리면 예약 상태를 '대출완료'로 바꿈"""
    reserves = load(RESERVES_FILE)
    for r in reserves:
        if r["user_id"] == user_id and r["book_id"] == book_id and r["state"] == "예약중":
            r["state"] = "대출완료"
            break
    save(RESERVES_FILE, reserves)


def notify_next(book_id):
    """반납 후 다음 예약자 아이디를 돌려줌 (없으면 None)"""
    queue = waiting_list(book_id)
    if queue:
        print("[알림] 다음 예약자:", queue[0]["user_id"])
        return queue[0]["user_id"]
    return None


# ---------- 화면(GUI)에서 쓰는 함수 ----------

def reserve_book_gui(user_id, book_id):
    """도서 예약 → (True/False, 메시지)"""
    if not get_user(user_id):
        return False, "존재하지 않는 회원입니다."

    book = find(load(BOOKS_FILE), "book_id", book_id)
    if book is None:
        return False, "존재하지 않는 도서입니다."
    if is_borrowing(user_id, book_id):
        return False, "이미 대출 중인 도서입니다."
    if book["available_quantity"] > 0:
        return False, "재고가 있어 바로 대출할 수 있습니다."

    queue = [r["user_id"] for r in waiting_list(book_id)]
    if user_id in queue:
        return False, "이미 예약한 도서입니다."

    reserves = load(RESERVES_FILE)
    reserve_id = next_reserve_id(reserves)
    reserves.append({
        "reserve_id": reserve_id,
        "book_id": book_id,
        "user_id": user_id,
        "reserve_date": str(date.today()),
        "state": "예약중",
    })
    save(RESERVES_FILE, reserves)

    return True, f"예약 완료!\n예약번호: {reserve_id}\n대기 순번: {len(queue) + 1}번"


def get_my_reservations_gui(user_id):
    """내 예약 목록 → ["r001 - 책 제목 / 대기 1번", ...]"""
    books = load(BOOKS_FILE)
    result = []

    for r in load(RESERVES_FILE):
        if r["user_id"] == user_id and r["state"] == "예약중":
            book = find(books, "book_id", r["book_id"])
            title = book["title"] if book else "도서 정보 없음"
            ids = [w["reserve_id"] for w in waiting_list(r["book_id"])]
            order = ids.index(r["reserve_id"]) + 1
            result.append(f"{r['reserve_id']} - {title} / 대기 {order}번")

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


# ---------- 콘솔(글자 화면)용 함수 ----------

def reserve_book():
    user_id = input("유저 아이디: ").strip()
    book_id = input("예약할 도서번호: ").strip()
    print(reserve_book_gui(user_id, book_id)[1])


def show_my_reservations(user_id=None):
    if user_id is None:
        user_id = input("유저 아이디: ").strip()
    result = get_my_reservations_gui(user_id)
    print("\n".join(result) if result else "예약 중인 도서가 없습니다.")
    return result


def cancel_reservation():
    user_id = input("유저 아이디: ").strip()
    if show_my_reservations(user_id):
        reserve_id = input("취소할 예약번호: ").strip()
        print(cancel_reservation_gui(user_id, reserve_id)[1])