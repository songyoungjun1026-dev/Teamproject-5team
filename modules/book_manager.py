"""도서 검색 (담당: 김민재)"""
from data_manager import load, BOOKS_FILE


def find_books(keyword):
    """제목, 저자, 출판사에 검색어가 들어 있는 책 목록을 돌려준다"""
    keyword = keyword.strip().lower()
    result = []

    for book in load(BOOKS_FILE):
        text = book["title"] + " " + book["writer"] + " " + book["publisher"]
        if keyword in text.lower():
            result.append(book)

    return result


def search_books():
    """콘솔(글자 화면)용 도서 검색"""
    keyword = input("검색어(제목/저자/출판사): ")
    result = find_books(keyword)

    if len(result) == 0:
        print("검색 결과가 없습니다.")

    for book in result:
        print("[" + book["book_id"] + "] " + book["title"] + " / " + book["writer"] + " / " + book["publisher"])