"""GUI 담당: (김민재)"""

import tkinter as tk
from tkinter import messagebox, simpledialog
from datetime import date, timedelta

from data_manager import (
    load, save, find,
    BOOKS_FILE, USERS_FILE,
    LENDS_FILE
)

from lend_manager import (
    active_lends, next_lend_id,
    LOAN_DAYS, MAX_LOANS
)

from reservation_manager import (
    can_lend, mark_lent, notify_next,
    reserve_book_gui,
    get_my_reservations_gui,
    cancel_reservation_gui
)


class LibraryGUI:

    def __init__(self, root):
        self.root = root
        self.root.title("도서관 관리 프로그램")
        self.root.geometry("600x550")

        self.user_id = None

        tk.Label(
            root,
            text="도서관 관리 프로그램",
            font=("맑은 고딕", 18, "bold")
        ).pack(pady=10)

        self.info = tk.Label(root, text="로그인하지 않았습니다.")
        self.info.pack()

        tk.Button(root, text="회원가입", command=self.signup).pack(pady=3)
        tk.Button(root, text="로그인", command=self.login).pack(pady=3)

        buttons = [
            ("도서 검색", self.search),
            ("도서 대출", self.borrow),
            ("내 대출 목록", self.my_lends),
            ("도서 반납", self.return_book),
            ("도서 예약", self.reserve),
            ("내 예약 목록", self.my_reservations),
            ("예약 취소", self.cancel_reservation)
        ]

        for name, command in buttons:
            tk.Button(
                root,
                text=name,
                width=25,
                command=command
            ).pack(pady=3)

        self.result = tk.Listbox(root, width=70, height=10)
        self.result.pack(pady=10)

    # 결과 출력
    def show(self, items):
        self.result.delete(0, tk.END)

        for item in items:
            self.result.insert(tk.END, item)

    # 로그인 확인
    def check_login(self):
        if self.user_id is None:
            messagebox.showwarning("알림", "먼저 로그인하세요.")
            return False

        return True

    # 회원가입
    def signup(self):
        user_id = simpledialog.askstring(
            "회원가입", "사용할 아이디를 입력하세요."
        )

        if not user_id:
            return

        user_id = user_id.strip()
        users = load(USERS_FILE)

        for user in users:
            if user["user_id"] == user_id:
                messagebox.showwarning("오류", "이미 존재하는 아이디입니다.")
                return

        users.append({"user_id": user_id})
        save(USERS_FILE, users)

        messagebox.showinfo("완료", "회원가입이 완료되었습니다.")

    # 로그인
    def login(self):
        user_id = simpledialog.askstring(
            "로그인", "아이디를 입력하세요."
        )

        if not user_id:
            return

        user_id = user_id.strip()
        users = load(USERS_FILE)

        for user in users:
            if user["user_id"] == user_id:
                self.user_id = user_id
                self.info.config(text="현재 로그인: " + user_id)

                messagebox.showinfo("완료", "로그인되었습니다.")
                return

        messagebox.showerror("오류", "존재하지 않는 아이디입니다.")

    # 도서 검색
    def search(self):
        keyword = simpledialog.askstring(
            "도서 검색", "제목, 저자 또는 출판사를 입력하세요."
        )

        if not keyword:
            return

        books = load(BOOKS_FILE)
        result = []

        for book in books:
            text = (
                str(book.get("title", "")) +
                str(book.get("author", "")) +
                str(book.get("publisher", ""))
            )

            if keyword.lower() in text.lower():
                result.append(
                    f"{book['book_id']} - {book['title']}"
                )

        self.show(result if result else ["검색 결과가 없습니다."])

    # 도서 대출
    def borrow(self):
        if not self.check_login():
            return

        book_id = simpledialog.askstring(
            "도서 대출", "도서 번호를 입력하세요. (예: b001)"
        )

        if not book_id:
            return

        book_id = book_id.strip()

        books = load(BOOKS_FILE)
        lends = load(LENDS_FILE)

        if len(active_lends(lends, self.user_id)) >= MAX_LOANS:
            messagebox.showwarning(
                "알림", f"최대 {MAX_LOANS}권까지만 대출할 수 있습니다."
            )
            return

        book = find(books, "book_id", book_id)

        if book is None:
            messagebox.showerror("오류", "존재하지 않는 도서입니다.")
            return

        ok, msg = can_lend(book, self.user_id)

        if not ok:
            messagebox.showwarning("대출 불가", msg)
            return

        today = date.today()
        due = today + timedelta(days=LOAN_DAYS)

        lend_id = next_lend_id(lends)

        lends.append({
            "lend_id": lend_id,
            "book_id": book_id,
            "user_id": self.user_id,
            "lend_date": str(today),
            "due_date": str(due),
            "return_date": None,
            "state": "대출중"
        })

        book["available_quantity"] -= 1

        save(LENDS_FILE, lends)
        save(BOOKS_FILE, books)

        mark_lent(self.user_id, book_id)

        messagebox.showinfo(
            "대출 완료",
            f"{book['title']} 대출 완료!\n"
            f"대출번호: {lend_id}\n"
            f"반납 예정일: {due}"
        )

    # 내 대출 목록
    def my_lends(self):
        if not self.check_login():
            return

        books = load(BOOKS_FILE)
        lends = load(LENDS_FILE)

        mine = active_lends(lends, self.user_id)
        result = []

        for lend in mine:
            book = find(books, "book_id", lend["book_id"])

            if book:
                title = book["title"]
            else:
                title = "도서 정보 없음"

            result.append(
                f"{lend['lend_id']} - {title} / "
                f"반납 예정일: {lend['due_date']}"
            )

        self.show(result if result else ["대출 중인 도서가 없습니다."])

    # 도서 반납
    def return_book(self):
        if not self.check_login():
            return

        lends = load(LENDS_FILE)
        books = load(BOOKS_FILE)

        mine = active_lends(lends, self.user_id)

        if not mine:
            messagebox.showinfo("알림", "반납할 도서가 없습니다.")
            return

        result = []

        for lend in mine:
            book = find(books, "book_id", lend["book_id"])
            title = book["title"] if book else "도서 정보 없음"

            result.append(f"{lend['lend_id']} - {title}")

        self.show(result)

        lend_id = simpledialog.askstring(
            "도서 반납", "반납할 대출번호를 입력하세요."
        )

        if not lend_id:
            return

        lend = find(mine, "lend_id", lend_id.strip())

        if lend is None:
            messagebox.showerror("오류", "잘못된 대출번호입니다.")
            return

        book = find(books, "book_id", lend["book_id"])

        if book is None:
            messagebox.showerror("오류", "도서 정보를 찾을 수 없습니다.")
            return

        lend["return_date"] = str(date.today())
        lend["state"] = "반납완료"

        book["available_quantity"] += 1

        save(LENDS_FILE, lends)
        save(BOOKS_FILE, books)

        notify_next(lend["book_id"])

        messagebox.showinfo(
            "반납 완료",
            f"{book['title']} 반납 완료!"
        )

    # 도서 예약
    def reserve(self):
        if not self.check_login():
            return

        book_id = simpledialog.askstring(
            "도서 예약", "예약할 도서 번호를 입력하세요."
        )

        if not book_id:
            return

        ok, msg = reserve_book_gui(
            self.user_id,
            book_id.strip()
        )

        if ok:
            messagebox.showinfo("예약 완료", msg)
        else:
            messagebox.showwarning("예약 실패", msg)

    # 내 예약 목록
    def my_reservations(self):
        if not self.check_login():
            return

        result = get_my_reservations_gui(self.user_id)

        if result:
            self.show(result)
        else:
            self.show(["예약 중인 도서가 없습니다."])

    # 예약 취소
    def cancel_reservation(self):
        if not self.check_login():
            return

        result = get_my_reservations_gui(self.user_id)

        if not result:
            messagebox.showinfo("알림", "예약 중인 도서가 없습니다.")
            return

        self.show(result)

        reserve_id = simpledialog.askstring(
            "예약 취소",
            "취소할 예약번호를 입력하세요. (예: r001)"
        )

        if not reserve_id:
            return

        ok, msg = cancel_reservation_gui(
            self.user_id,
            reserve_id.strip()
        )

        if ok:
            messagebox.showinfo("완료", msg)
            self.my_reservations()
        else:
            messagebox.showerror("오류", msg)


if __name__ == "__main__":
    root = tk.Tk()
    app = LibraryGUI(root)
    root.mainloop()
