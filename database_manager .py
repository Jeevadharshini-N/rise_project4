"""
Industry-Oriented Python Database Management System
=====================================================
RISE Internship — Project 4 | Python Programming Domain

A command-line application that manages an Employee database using
SQLite + SQLAlchemy. Covers CRUD operations, query optimization,
data validation, error handling, and reporting.

Author : [Your Name]
Date   : [Today's Date]
"""

import re
import logging
from datetime import datetime
from sqlalchemy import (
    create_engine, Column, Integer, String,
    Float, DateTime, Index, text
)
from sqlalchemy.orm import DeclarativeBase, Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

# ──────────────────────────────────────────────
# LOGGING SETUP
# ──────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  [%(levelname)s]  %(message)s",
    handlers=[
        logging.FileHandler("database.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# DATABASE SETUP — SQLite file: company.db
# ──────────────────────────────────────────────
engine = create_engine("sqlite:///company.db", echo=False)


class Base(DeclarativeBase):
    pass


class Employee(Base):
    """Employee table schema."""
    __tablename__ = "employees"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    name       = Column(String(100), nullable=False)
    email      = Column(String(150), unique=True, nullable=False)
    department = Column(String(50),  nullable=False)
    salary     = Column(Float,       nullable=False)
    joined_on  = Column(DateTime,    default=datetime.utcnow)

    # Query optimization — index on department for fast filtering
    __table_args__ = (
        Index("idx_department", "department"),
    )

    def __repr__(self):
        return (f"Employee(id={self.id}, name={self.name!r}, "
                f"dept={self.department!r}, salary={self.salary})")


# Create tables
Base.metadata.create_all(engine)
logger.info("Database ready: company.db")


# ──────────────────────────────────────────────
# DATA VALIDATION
# ──────────────────────────────────────────────

def validate_email(email: str) -> bool:
    """Check email format using regex."""
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w{2,}$"
    return bool(re.match(pattern, email))


def validate_salary(salary: str) -> float | None:
    """Return float if valid positive number, else None."""
    try:
        value = float(salary)
        return value if value > 0 else None
    except ValueError:
        return None


def validate_name(name: str) -> bool:
    """Name must be 2–100 characters, letters and spaces only."""
    return bool(re.match(r"^[A-Za-z ]{2,100}$", name.strip()))


# ──────────────────────────────────────────────
# CRUD OPERATIONS
# ──────────────────────────────────────────────

def add_employee(name: str, email: str, department: str, salary: float) -> bool:
    """INSERT a new employee. Returns True on success."""
    try:
        with Session(engine) as session:
            emp = Employee(
                name=name.strip(),
                email=email.strip().lower(),
                department=department.strip(),
                salary=salary
            )
            session.add(emp)
            session.commit()
            logger.info(f"Added employee: {name} ({email})")
            print(f"\n  ✅  Employee '{name}' added successfully (ID: {emp.id})")
            return True

    except IntegrityError:
        logger.warning(f"Duplicate email: {email}")
        print(f"\n  ❌  Email '{email}' already exists in the database.")
        return False
    except SQLAlchemyError as e:
        logger.error(f"Add employee failed: {e}")
        print(f"\n  ❌  Database error: {e}")
        return False


def view_all_employees():
    """SELECT all employees and print as a table."""
    try:
        with Session(engine) as session:
            employees = session.query(Employee).order_by(Employee.id).all()

        if not employees:
            print("\n  No employees found.")
            return

        print("\n" + "─" * 80)
        print(f"  {'ID':<5} {'Name':<22} {'Email':<28} {'Dept':<15} {'Salary':>10}")
        print("─" * 80)
        for e in employees:
            print(f"  {e.id:<5} {e.name:<22} {e.email:<28} {e.department:<15} ₹{e.salary:>9,.0f}")
        print("─" * 80)
        print(f"  Total: {len(employees)} employee(s)\n")

    except SQLAlchemyError as e:
        logger.error(f"View all failed: {e}")
        print(f"\n  ❌  Database error: {e}")


def search_employee(keyword: str):
    """SELECT employees matching name or department (case-insensitive)."""
    try:
        with Session(engine) as session:
            results = session.query(Employee).filter(
                (Employee.name.ilike(f"%{keyword}%")) |
                (Employee.department.ilike(f"%{keyword}%"))
            ).all()

        if not results:
            print(f"\n  No results found for '{keyword}'.")
            return

        print(f"\n  Search results for '{keyword}':")
        print("─" * 80)
        for e in results:
            print(f"  ID:{e.id}  {e.name}  |  {e.department}  |  {e.email}  |  ₹{e.salary:,.0f}")
        print("─" * 80)

    except SQLAlchemyError as e:
        logger.error(f"Search failed: {e}")
        print(f"\n  ❌  Database error: {e}")


def update_employee(emp_id: int, field: str, new_value):
    """UPDATE a single field for an employee by ID."""
    allowed_fields = {"name", "email", "department", "salary"}
    if field not in allowed_fields:
        print(f"\n  ❌  Invalid field '{field}'. Choose: {allowed_fields}")
        return

    try:
        with Session(engine) as session:
            emp = session.get(Employee, emp_id)
            if not emp:
                print(f"\n  ❌  No employee found with ID {emp_id}.")
                return

            old_value = getattr(emp, field)
            setattr(emp, field, new_value)
            session.commit()
            logger.info(f"Updated ID {emp_id}: {field} '{old_value}' → '{new_value}'")
            print(f"\n  ✅  Updated {field} for '{emp.name}': {old_value} → {new_value}")

    except IntegrityError:
        print(f"\n  ❌  Email already in use by another employee.")
    except SQLAlchemyError as e:
        logger.error(f"Update failed: {e}")
        print(f"\n  ❌  Database error: {e}")


def delete_employee(emp_id: int):
    """DELETE an employee by ID."""
    try:
        with Session(engine) as session:
            emp = session.get(Employee, emp_id)
            if not emp:
                print(f"\n  ❌  No employee found with ID {emp_id}.")
                return
            name = emp.name
            session.delete(emp)
            session.commit()
            logger.info(f"Deleted employee ID {emp_id}: {name}")
            print(f"\n  ✅  Employee '{name}' deleted.")

    except SQLAlchemyError as e:
        logger.error(f"Delete failed: {e}")
        print(f"\n  ❌  Database error: {e}")


# ──────────────────────────────────────────────
# REPORT GENERATION
# ──────────────────────────────────────────────

def generate_report():
    """Generate a department-wise salary summary report."""
    try:
        with Session(engine) as session:
            # Optimized aggregate query
            rows = session.execute(text("""
                SELECT department,
                       COUNT(*)        AS headcount,
                       AVG(salary)     AS avg_salary,
                       MAX(salary)     AS max_salary,
                       MIN(salary)     AS min_salary
                FROM employees
                GROUP BY department
                ORDER BY avg_salary DESC
            """)).fetchall()

            total_emp = session.query(Employee).count()

        if not rows:
            print("\n  No data to report.")
            return

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        report_file = f"report_{timestamp}.txt"

        with open(report_file, "w", encoding="utf-8") as f:
            f.write("=" * 60 + "\n")
            f.write("  EMPLOYEE DATABASE — DEPARTMENT REPORT\n")
            f.write("=" * 60 + "\n")
            f.write(f"  Generated : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"  Total employees: {total_emp}\n")
            f.write("=" * 60 + "\n\n")

            for row in rows:
                f.write(f"Department : {row.department}\n")
                f.write(f"  Headcount  : {row.headcount}\n")
                f.write(f"  Avg Salary : ₹{row.avg_salary:,.0f}\n")
                f.write(f"  Max Salary : ₹{row.max_salary:,.0f}\n")
                f.write(f"  Min Salary : ₹{row.min_salary:,.0f}\n\n")

        print(f"\n  📄  Report saved to: {report_file}")
        logger.info(f"Report generated: {report_file}")

        # Also print to screen
        print("\n" + "─" * 60)
        print(f"  {'Department':<18} {'Count':>6} {'Avg Salary':>12}")
        print("─" * 60)
        for row in rows:
            print(f"  {row.department:<18} {row.headcount:>6} ₹{row.avg_salary:>10,.0f}")
        print("─" * 60)

    except SQLAlchemyError as e:
        logger.error(f"Report failed: {e}")
        print(f"\n  ❌  Database error: {e}")


# ──────────────────────────────────────────────
# COMMAND-LINE MENU
# ──────────────────────────────────────────────

def get_input(prompt: str) -> str:
    return input(f"  {prompt}").strip()


def menu_add():
    print("\n  — Add New Employee —")
    name = get_input("Name             : ")
    if not validate_name(name):
        print("  ❌  Invalid name (letters and spaces only, 2–100 chars).")
        return

    email = get_input("Email            : ")
    if not validate_email(email):
        print("  ❌  Invalid email format.")
        return

    department = get_input("Department       : ")
    if not department:
        print("  ❌  Department cannot be empty.")
        return

    salary_str = get_input("Salary (₹)       : ")
    salary = validate_salary(salary_str)
    if salary is None:
        print("  ❌  Salary must be a positive number.")
        return

    add_employee(name, email, department, salary)


def menu_update():
    print("\n  — Update Employee —")
    try:
        emp_id = int(get_input("Employee ID : "))
    except ValueError:
        print("  ❌  ID must be a number.")
        return

    print("  Fields: name | email | department | salary")
    field = get_input("Field to update : ").lower()

    new_value = get_input(f"New value for '{field}': ")

    if field == "salary":
        val = validate_salary(new_value)
        if val is None:
            print("  ❌  Salary must be a positive number.")
            return
        new_value = val
    elif field == "email" and not validate_email(new_value):
        print("  ❌  Invalid email format.")
        return
    elif field == "name" and not validate_name(new_value):
        print("  ❌  Invalid name.")
        return

    update_employee(emp_id, field, new_value)


def menu_delete():
    print("\n  — Delete Employee —")
    try:
        emp_id = int(get_input("Employee ID to delete: "))
    except ValueError:
        print("  ❌  ID must be a number.")
        return
    confirm = get_input(f"Confirm delete ID {emp_id}? (yes/no): ")
    if confirm.lower() == "yes":
        delete_employee(emp_id)
    else:
        print("  Cancelled.")


def main():
    while True:
        print("\n" + "=" * 45)
        print("   RISE DB Manager — Employee System")
        print("=" * 45)
        print("  1. Add employee")
        print("  2. View all employees")
        print("  3. Search employee")
        print("  4. Update employee")
        print("  5. Delete employee")
        print("  6. Generate department report")
        print("  0. Exit")
        print("─" * 45)

        choice = get_input("Choose an option: ")

        if   choice == "1": menu_add()
        elif choice == "2": view_all_employees()
        elif choice == "3":
            kw = get_input("Search by name or department: ")
            search_employee(kw)
        elif choice == "4": menu_update()
        elif choice == "5": menu_delete()
        elif choice == "6": generate_report()
        elif choice == "0":
            print("\n  Goodbye! 👋\n")
            break
        else:
            print("  ❌  Invalid option. Please choose 0–6.")


if __name__ == "__main__":
    main()
