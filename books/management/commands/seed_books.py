from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from books.models import Book

C, L, S = Book.Category, Book.ListingType, Book.Status
SAMPLES = [
    ("Introduction to Algorithms", "Cormen, Leiserson, Rivest, Stein", "9780262033848", 3, "Algorithms", C.TEXTBOOK, L.LEND),
    ("Clean Code", "Robert C. Martin", "9780132350884", 1, "Software Engineering", C.MANUAL, L.SWAP),
    ("The C Programming Language", "Kernighan & Ritchie", "9780131103627", 2, "Programming", C.MANUAL, L.BOTH),
    ("Computer Networking: A Top-Down Approach", "Kurose & Ross", "9780133594140", 7, "Computer Networks", C.TEXTBOOK, L.LEND),
    ("Operating System Concepts", "Silberschatz, Galvin, Gagne", "9781118063330", 9, "Operating Systems", C.TEXTBOOK, L.BOTH),
    ("Database System Concepts", "Silberschatz, Korth, Sudarshan", "9780078022159", 6, "Databases", C.TEXTBOOK, L.LEND),
    ("Artificial Intelligence: A Modern Approach", "Russell & Norvig", "9780136042594", 3, "Artificial Intelligence", C.TEXTBOOK, L.LEND),
    ("Design Patterns", "Gamma, Helm, Johnson, Vlissides", "9780201633610", 1, "Software Engineering", C.MANUAL, L.SWAP),
    ("Pattern Recognition and Machine Learning", "Christopher Bishop", "9780387310732", 1, "Machine Learning", C.TEXTBOOK, L.LEND),
    ("Deep Learning", "Goodfellow, Bengio, Courville", "9780262035613", 1, "Machine Learning", C.TEXTBOOK, L.BOTH),
    ("Introduction to the Theory of Computation", "Michael Sipser", "9781133187790", 3, "Theory of Computation", C.TEXTBOOK, L.LEND),
    ("Computer Organization and Design", "Patterson & Hennessy", "9780124077263", 5, "Computer Architecture", C.TEXTBOOK, L.SWAP),
    ("GATE CSE Previous Year Solved Papers", "Made Easy Team", "9788193151259", 1, "Exam Prep", C.EXAM, L.LEND),
    ("DSA Interview Cheat-sheets (printed)", "Seminar Group 4", "9780000000002", 1, "Exam Prep", C.NOTES, L.SWAP),
]


class Command(BaseCommand):
    help = "Create demo users and sample book listings."

    def handle(self, *args, **options):
        owners = []
        for name in ("ananya", "rahul", "meera"):
            u, created = User.objects.get_or_create(username=name, defaults={"email": f"{name}@example.com"})
            if created:
                u.set_password("Books@12345")
                u.save()
            owners.append(u)
        for i, (title, author, isbn, edition, subject, cat, lt) in enumerate(SAMPLES):
            Book.objects.get_or_create(
                owner=owners[i % 3], isbn=isbn,
                defaults=dict(
                    title=title, author=author, edition=edition, subject=subject, category=cat, listing_type=lt,
                    condition=[Book.Condition.GOOD, Book.Condition.NEW, Book.Condition.FAIR][i % 3],
                    status=[S.AVAILABLE, S.AVAILABLE, S.BORROWED, S.AVAILABLE, S.RESERVED][i % 5],
                    copies=1 + i % 3,
                    description=f"Handy for {subject.lower()} coursework. Pick-up from the common room, Block B.",
                ),
            )
        self.stdout.write(self.style.SUCCESS("Seeded. Logins: ananya / rahul / meera, password Books@12345"))
