"""Pagination contract tests."""

import pytest
from datanexus_shared.pagination import Page, PageParams
from pydantic import ValidationError


class TestPageParams:
    def test_offset_first_page(self) -> None:
        assert PageParams(page=1, page_size=50).offset == 0

    def test_offset_later_page(self) -> None:
        assert PageParams(page=3, page_size=20).offset == 40

    def test_page_size_capped(self) -> None:
        with pytest.raises(ValidationError):
            PageParams(page=1, page_size=500)

    def test_page_must_be_positive(self) -> None:
        with pytest.raises(ValidationError):
            PageParams(page=0)


class TestPage:
    def test_total_pages_exact(self) -> None:
        page = Page[int](items=[1, 2], total=100, page=1, page_size=50)
        assert page.total_pages == 2

    def test_total_pages_rounds_up(self) -> None:
        page = Page[int](items=[], total=101, page=1, page_size=50)
        assert page.total_pages == 3

    def test_total_pages_empty(self) -> None:
        page = Page[str](items=[], total=0, page=1, page_size=50)
        assert page.total_pages == 0
