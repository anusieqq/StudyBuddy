"""Small bilingual passage ranker for campus questions."""
import math
import re
from collections import Counter

from tutor import normalized

ALIASES = {
    'stypend':'scholarship','socjal':'social','zapis':'enrolment','rekrut':'admission',
    'sesj':'examination','egzamin':'examination','dziekan':'dean','dochod':'income',
    'rodzin':'family','popraw':'retake','termin':'deadline','wniosek':'application',
    'przedmiot':'course','zajec':'course','rejestr':'registration','platn':'fee',
    'harmonogram':'schedule',
}
ENGLISH = {'courses':'course','enrol':'enrolment','enroll':'enrolment','enrollment':'enrolment',
           'exams':'examination','exam':'examination','retakes':'retake','register':'registration',
           'schedules':'schedule','scholarships':'scholarship','applications':'application'}
STOP = set("""the a an is are to of for in on and what how do i my can need documents when where
which does should please about from will be does it that with you your czy jak jakie jaki jaka
kiedy gdzie na do i w z o sa potrzebne potrzebuje dokumenty dokumentow jest dla sie siego""".split())


def tokens(text, expand=False):
    words = [ENGLISH.get(w,w) for w in re.findall(r'[^\W\d_]+', normalized(text)) if len(w) > 2 and w not in STOP]
    if expand:
        words += [value for prefix,value in ALIASES.items() if any(w.startswith(prefix) for w in words)]
    return words


def rank(question, sources, split_passages):
    query = set(tokens(question, True))
    if not query:
        return []
    documents = [(source, passage, Counter(tokens(passage)), set(tokens(source['title'])))
                 for source in sources for passage in split_passages(source)]
    if not documents:
        return []
    average = sum(sum(counts.values()) for _,_,counts,_ in documents) / len(documents) or 1
    frequency = {term:sum(term in counts or term in title for _,_,counts,title in documents) for term in query}
    ranked = []
    for source, passage, counts, title in documents:
        matched = query & (set(counts) | title)
        if not (query & set(counts)) or len(matched) < min(2, len(query)):
            continue
        length = sum(counts.values())
        score = 0
        for term in matched:
            idf = math.log(1 + (len(documents)-frequency[term]+0.5)/(frequency[term]+0.5))
            tf = counts[term]
            score += idf * (tf*2.2/(tf+1.2*(0.25+0.75*length/average)) if tf else 0)
            if term in title:
                score += 0.6*idf
        ranked.append((score,passage,source))
    return sorted(ranked,key=lambda item:item[0],reverse=True)
