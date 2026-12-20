"""Original concept questions for the offline sample lessons."""

# Each entry contains a question, its answer and two distractors.
QUESTIONS = {
    'Światło i energia': ('Co przekształca fotosynteza?', 'Energię światła w energię chemiczną', 'Energię chemiczną w cieplną', 'Tlen w dwutlenek węgla'),
    'Woda i tlen': ('Skąd pochodzi tlen uwalniany w fazie zależnej od światła?', 'Z rozkładu wody', 'Z rozpadu glukozy', 'Z wiązania dwutlenku węgla'),
    'Cykl Calvina': ('Co wykorzystuje cykl Calvina do wiązania CO₂?', 'ATP i NADPH', 'Tylko tlen', 'Wyłącznie wodę'),
    'Czynniki ograniczające': ('Dlaczego zwiększenie natężenia światła może nie przyspieszyć fotosyntezy?', 'Inny czynnik może ją ograniczać', 'Światło zawsze zatrzymuje fotosyntezę', 'Rośliny nie wykorzystują światła'),
    'Light and energy': ('What energy conversion occurs in photosynthesis?', 'Light energy into chemical energy', 'Chemical energy into heat only', 'Oxygen into carbon dioxide'),
    'Water and oxygen': ('Where does the oxygen released in light-dependent reactions come from?', 'Splitting water', 'Breaking down glucose', 'Fixing carbon dioxide'),
    'The Calvin cycle': ('What does the Calvin cycle use to fix carbon dioxide?', 'ATP and NADPH', 'Only oxygen', 'Only water'),
    'Limiting factors': ('Why might more light fail to increase photosynthesis?', 'Another factor may be limiting it', 'Light always stops photosynthesis', 'Plants do not use light'),
    'Porządek elementów': ('Co zachowuje sortowanie stabilne?', 'Względną kolejność równych elementów', 'Pierwotną kolejność wszystkich elementów', 'Rozmiar elementów'),
    'Quicksort': ('Jak quicksort dzieli elementy?', 'Względem pivota', 'Wyłącznie na równe połowy', 'Według czasu ich dodania'),
    'Merge sort': ('Jak działa merge sort?', 'Dzieli kolekcję i scala posortowane części', 'Wybiera wyłącznie największy element', 'Porównuje każdy element tylko z sąsiadem'),
    'Wybór algorytmu': ('Co charakteryzuje merge sort?', 'Przewidywalna złożoność i zwykle dodatkowa pamięć', 'Zawsze kwadratowa złożoność', 'Brak potrzeby scalania'),
    'Sorting and order': ('What does a stable sort preserve?', 'Relative order of equal elements', 'The original order of every element', 'The size of each element'),
    'Quicksort': ('How does quicksort partition elements?', 'Around a pivot', 'Always into equal halves', 'By insertion time'),
    'Merge sort': ('How does merge sort work?', 'It divides and merges sorted parts', 'It only selects the largest element', 'It compares each element only with its neighbor'),
    'Choosing an algorithm': ('What is typical of merge sort?', 'Predictable complexity and usually extra memory use', 'Always quadratic complexity', 'No merging step'),
    'Klucze': ('Co identyfikuje klucz główny?', 'Jeden wiersz tabeli', 'Wszystkie kolumny naraz', 'Wyłącznie nazwę tabeli'),
    'Relacje': ('Jak można zapisać relację jeden do wielu?', 'Kluczem obcym po stronie wielu', 'Usuwając klucze z obu tabel', 'Wyłącznie przez kolejność wierszy'),
    'Normalizacja': ('Po co normalizuje się tabele?', 'Aby ograniczyć nadmiarowość i anomalie', 'Aby zwiększyć liczbę kopii danych', 'Aby usunąć wszystkie relacje'),
    'Atomowość': ('Co oznacza atomowość transakcji?', 'Wszystkie operacje zachodzą albo żadna', 'Każda operacja trwa tyle samo', 'Transakcja nie może się nie udać'),
    'Keys': ('What does a primary key identify?', 'One row in a table', 'Every column at once', 'Only the table name'),
    'Relationships': ('How can a one-to-many relationship be represented?', 'A foreign key on the many side', 'Removing keys from both tables', 'Only by row order'),
    'Normalization': ('Why normalize tables?', 'To reduce redundancy and anomalies', 'To increase duplicate data', 'To remove all relationships'),
    'Atomicity': ('What does transaction atomicity mean?', 'All operations take effect or none do', 'Every operation takes the same time', 'A transaction cannot fail'),
}

# Titles shared by Polish and English lessons have language-specific wording.
POLISH_QUESTIONS = {
    'Quicksort': ('Jak quicksort dzieli elementy?', 'Względem pivota', 'Wyłącznie na równe połowy', 'Według czasu ich dodania'),
    'Merge sort': ('Jak działa merge sort?', 'Dzieli kolekcję i scala posortowane części', 'Wybiera wyłącznie największy element', 'Porównuje każdy element tylko z sąsiadem'),
}


def concept_quiz(title, body, language):
    from course_studio import quiz_from_text
    import random
    entry = (POLISH_QUESTIONS.get(title) if language == 'pl' else None) or QUESTIONS.get(title)
    if not entry:
        return quiz_from_text(title,body,language)
    question, answer, *other = entry
    options = [answer, *other]
    random.Random(title + question).shuffle(options)
    return [{'question':question,'answer':answer,'options':options,'explanation':body}]
