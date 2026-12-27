"""sec_form_d: see ``README.md``."""

from components.sec_form_d.component_signature import (
    Address,
    Filing,
    SecFormDInput,
    SecFormDOutput,
)
from components.sec_form_d.sec_form_d import sec_form_d

# Exactly one function (the entry point), plus Pydantic models and exceptions.
__all__ = ["Address", "Filing", "SecFormDInput", "SecFormDOutput", "sec_form_d"]
