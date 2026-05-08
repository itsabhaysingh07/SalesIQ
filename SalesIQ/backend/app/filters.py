from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import Query


def comma_list(v: str | None) -> list[str] | None:
    if v is None:
        return None
    items = [x.strip() for x in v.split(",")]
    items = [x for x in items if x]
    return items or None


DateParam = Annotated[date | None, Query(default=None)]
StrParam = Annotated[str | None, Query(default=None)]


class FilterParams:
    def __init__(
        self,
        start_date: DateParam = None,
        end_date: DateParam = None,
        region: StrParam = None,
        state: StrParam = None,
        category: StrParam = None,
        sub_category: StrParam = None,
        segment: StrParam = None,
        ship_mode: StrParam = None,
        customer: StrParam = None,
        product: StrParam = None,
    ) -> None:
        self.start_date = start_date
        self.end_date = end_date
        self.region = comma_list(region)
        self.state = comma_list(state)
        self.category = comma_list(category)
        self.sub_category = comma_list(sub_category)
        self.segment = comma_list(segment)
        self.ship_mode = comma_list(ship_mode)
        self.customer = comma_list(customer)
        self.product = comma_list(product)

