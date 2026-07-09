"""
Registers every tool in the system into the global tool_registry.
Called once at application startup (see app.main / ingestion scripts).
"""
import logging

from app.tools.admin_tools import register_admin_tools
from app.tools.director_tools import register_director_tools
from app.tools.faculty_tools import register_faculty_tools
from app.tools.hod_tools import register_hod_tools
from app.tools.permission import tool_registry
from app.tools.shared_tools import register_shared_tools
from app.tools.student_tools import register_student_tools
from app.tools.tp_tools import register_tp_tools

logger = logging.getLogger(__name__)

_initialized = False


def bootstrap_tools() -> None:
    global _initialized
    if _initialized:
        return
    register_shared_tools()
    register_student_tools()
    register_faculty_tools()
    register_hod_tools()
    register_tp_tools()
    register_admin_tools()
    register_director_tools()
    _initialized = True
    logger.info("Registered %d tools across all agents.", len(tool_registry.all_tools()))
