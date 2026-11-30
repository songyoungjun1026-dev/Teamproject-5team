"""GUI 담당: (김민재)"""
import tkinter as tk
from tkinter import messagebox, simpledialog

from data_manager import load, save, USERS_FILE
from book_manager import find_books
from lend_manager import lend_gui, return_gui, my_lend_list
from reservation_manager import reserve_book_gui, get_my_reservations_gui, cancel_reservation_gui


class LibraryGUI:

    def __init__(self, root):
        self.root = root
        self.root.title("도서관 관리 프로그램")
        self.root.geometry("600x550")
        self.user_id = None          # 로그인한 회원 아이디 (처음엔 없음)

        tk.Label(root, text="도서관 관리 프로그램", font=("맑은 고딕", 18, "bold")).pack(pady=10)

        self.info = tk.Label(root, text="로그인하지 않았습니다.")
        self.info.pack()

        tk.Button(root, text="회원가입", command=self.signup).pack(pady=3)
        tk.Button(root, text="로그인", command=self.login).pack(pady=3)

        tk.Button(root, text="도서 검색", width=25, command=self.search).pack(pady=3)
        tk.Button(root, text="도서 대출", width=25, command=self.borrow).pack(pady=3)
        tk.Button(root, text="내 대출 목록", width=25, command=self.my_lends).pack(pady=3)
        tk.Button(root, text="도서 반납", width=25, command=self.return_book).pack(pady=3)
        tk.Button(root, text="도서 예약", width=25, command=self.reserve).pack(pady=3)
        tk.Button(root, text="내 예약 목록", width=25, command=self.my_reservations).pack(pady=3)
        tk.Button(root, text="예약 취소", width=25, command=self.cancel_reservation).pack(pady=3)

        self.result = tk.Listbox(root, width=70, height=10)
        self.result.pack(pady=10)

    # 아래 결과 칸에 목록 보여주기
    def show(self, items):
        self.result.delete(0, tk.END)
        for item in items:
            self.result.insert(tk.END, item)

    # 로그인 했는지 확인
    def check_login(self):
        if self.user_id is None:
            messagebox.showwarning("알림", "먼저 로그인하세요.")
            return False
        return True

    # 성공이면 정보창, 실패면 경고창
    def popup(self, ok, msg):
        if ok:
            messagebox.showinfo("완료", msg)
        else:
            messagebox.showwarning("알림", msg)

    def signup(self):
        user_id = simpledialog.askstring("회원가입", "사용할 아이디를 입력하세요.")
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

    def login(self):
        user_id = simpledialog.askstring("로그인", "아이디를 입력하세요.")
        if not user_id:
            return
        user_id = user_id.strip()

        for user in load(USERS_FILE):
            if user["user_id"] == user_id:
                self.user_id = user_id
                self.info.config(text="현재 로그인: " + user_id)
                messagebox.showinfo("완료", "로그인되었습니다.")
                return

        messagebox.showerror("오류", "존재하지 않는 아이디입니다.")

    def search(self):
        keyword = simpledialog.askstring("도서 검색", "제목, 저자 또는 출판사를 입력하세요.")
        if not keyword:
            return

        result = []
        for book in find_books(keyword):
            result.append(book["book_id"] + " - " + book["title"])

        if len(result) == 0:
            result.append("검색 결과가 없습니다.")
        self.show(result)

    def borrow(self):
        if not self.check_login():
            return
        book_id = simpledialog.askstring("도서 대출", "도서 번호를 입력하세요. (예: b001)")
        if not book_id:
            return
        ok, msg = lend_gui(self.user_id, book_id.strip())
        self.popup(ok, msg)

    def my_lends(self):
        if not self.check_login():
            return
        result = my_lend_list(self.user_id)
        if len(result) == 0:
            result.append("대출 중인 도서가 없습니다.")
        self.show(result)

    def return_book(self):
        if not self.check_login():
            return
        result = my_lend_list(self.user_id)
        if len(result) == 0:
            messagebox.showinfo("알림", "반납할 도서가 없습니다.")
            return
        self.show(result)

        lend_id = simpledialog.askstring("도서 반납", "반납할 대출번호를 입력하세요.")
        if not lend_id:
            return
        ok, msg = return_gui(self.user_id, lend_id.strip())
        self.popup(ok, msg)

    def reserve(self):
        if not self.check_login():
            return
        book_id = simpledialog.askstring("도서 예약", "예약할 도서 번호를 입력하세요.")
        if not book_id:
            return
        ok, msg = reserve_book_gui(self.user_id, book_id.strip())
        self.popup(ok, msg)

    def my_reservations(self):
        if not self.check_login():
            return
        result = get_my_reservations_gui(self.user_id)
        if len(result) == 0:
            result.append("예약 중인 도서가 없습니다.")
        self.show(result)

    def cancel_reservation(self):
        if not self.check_login():
            return
        result = get_my_reservations_gui(self.user_id)
        if len(result) == 0:
            messagebox.showinfo("알림", "예약 중인 도서가 없습니다.")
            return
        self.show(result)

        reserve_id = simpledialog.askstring("예약 취소", "취소할 예약번호를 입력하세요. (예: r001)")
        if not reserve_id:
            return
        ok, msg = cancel_reservation_gui(self.user_id, reserve_id.strip())
        self.popup(ok, msg)
        if ok:
            self.my_reservations()


if __name__ == "__main__":
    root = tk.Tk()
    app = LibraryGUI(root)
    root.mainloop()
