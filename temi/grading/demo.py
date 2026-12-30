"""Run with: python -m temi.grading.demo"""

from dataclasses import replace
from decimal import Decimal as D

from temi.grading.jury import simulate
from temi.grading.lmd import LmdPolicy, Unit, semester_report
from temi.grading.marks import Subject


def _unit(code: str, devoir: str, examen: str | None) -> Unit:
    marks = {"devoir": [D(devoir)], "examen": [D(examen) if examen else None]}
    subject = Subject(f"{code}1", D(1), {"devoir": D("0.4"), "examen": D("0.6")}, marks)
    return Unit(code, 6, [subject])


STUDENTS = {
    "Aïcha": [_unit("STAT", "15", "14"), _unit("ECO", "13", "12")],
    "Codjo": [_unit("STAT", "12", "12"), _unit("ECO", "7", "7")],
    "Shegun": [_unit("STAT", "15", "14"), _unit("ECO", "9", "8")],
    "Fémi": [_unit("STAT", "16", None), _unit("ECO", "11", "13")],
}


def main() -> None:
    flexible = LmdPolicy()
    schools = {"École souple": flexible, "École stricte": replace(flexible, compensation=False)}
    for school, policy in schools.items():
        print(f"\n{school}")
        for student, units in STUDENTS.items():
            report = semester_report(units, policy)
            state = "définitif" if report.average.complete else "provisoire"
            print(f"  {student:<6} {report.average.value:>5} ({state}), {report.credits} crédits")

    print("\nJury : et si on compensait à partir de 9,5 ?")
    for change in simulate(STUDENTS, flexible, replace(flexible, compensation_mark=D("9.5"))):
        print(f"  {change.student} : {change.before} -> {change.after} crédits")


if __name__ == "__main__":
    main()
