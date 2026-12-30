"""Models under test. Each takes prompts and returns one (label or None, confidence or None) per text."""
import json
import math
import os
import re
import urllib.parse
import urllib.request
from collections import Counter

from .privacy import find
from .task import fill


class PrivacyError(RuntimeError):
    pass


class ChatModel:
    """Any server with an OpenAI-style chat API: LM Studio, Ollama, vLLM or a hosted service."""

    def __init__(self, name, url=None, ask=None, allow_personal_data=False):
        self.name, self.url = name, url or os.environ.get("TRUST_LLM_URL", "http://127.0.0.1:1234/v1")
        self.ask, self.allow = ask or self._ask, allow_personal_data

    def is_local(self):
        return urllib.parse.urlparse(self.url).hostname in ("127.0.0.1", "localhost", "::1")

    def _ask(self, prompt):
        headers = {"Content-Type": "application/json"}
        if os.environ.get("TRUST_LLM_KEY"):
            headers["Authorization"] = "Bearer " + os.environ["TRUST_LLM_KEY"]
        body = {"model": self.name, "temperature": 0, "messages": [{"role": "user", "content": prompt}]}
        request = urllib.request.Request(self.url.rstrip("/") + "/chat/completions", json.dumps(body).encode(), headers)
        with urllib.request.urlopen(request, timeout=180) as r:
            return json.load(r)["choices"][0]["message"]["content"]

    def answer(self, prompt, texts):
        if not self.is_local() and not self.allow:
            flagged = [(i, sorted({kind for kind, _ in find(t)})) for i, t in enumerate(texts) if find(t)]
            if flagged:
                raise PrivacyError(f"{len(flagged)} texts seem to contain personal information, so nothing was sent to "
                                   f"{urllib.parse.urlparse(self.url).hostname}. First: item {flagged[0][0]}, {', '.join(flagged[0][1])}")
        return [(read_label(self.ask(fill(prompt, t)), prompt["words"]), None) for t in texts]


def read_label(reply, words):
    """The label whose answer word appears. None if there is no answer word, or words for two labels."""
    found = {label for label, options in words.items() if any(re.search(rf"\b{re.escape(w)}\b", reply, re.I) for w in options)}
    return found.pop() if len(found) == 1 else None


class FillMaskModel:
    """A model like BERT that fills in a blank. The template must contain [MASK].

    Its answer is the label whose words it finds most likely in the blank.
    """

    def __init__(self, name, batch=32):
        import torch
        from transformers import AutoModelForMaskedLM, AutoTokenizer
        self.torch, self.name, self.batch = torch, name, batch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tok = AutoTokenizer.from_pretrained(name)
        self.model = AutoModelForMaskedLM.from_pretrained(name).to(self.device).eval()

    def answer(self, prompt, texts):
        labels, out = list(prompt["words"]), []
        ids = [[self.tok.convert_tokens_to_ids(w) for w in prompt["words"][label]] for label in labels]
        if any(i == self.tok.unk_token_id for row in ids for i in row):
            raise ValueError("every answer word must be a single word the model knows")
        # Shorten long texts so that the question after them is never cut off.
        room = 500 - len(self.tok(fill(prompt, "")).input_ids)
        short = [self.tok.decode(self.tok(t, add_special_tokens=False, truncation=True, max_length=room).input_ids) for t in texts]
        full = [fill(prompt, t).replace("[MASK]", self.tok.mask_token) for t in short]
        for i in range(0, len(full), self.batch):
            x = self.tok(full[i:i + self.batch], return_tensors="pt", padding=True).to(self.device)
            with self.torch.no_grad():
                logits = self.model(**x).logits
            for row, tokens in zip(logits, x.input_ids):
                p = row[(tokens == self.tok.mask_token_id).nonzero()[-1, 0]].float().softmax(-1)
                score = [float(p[j].mean()) for j in ids]
                best = max(range(len(labels)), key=score.__getitem__)
                out.append((labels[best], score[best] / sum(score)))
        return out


class Majority:
    """Always gives the most common answer. Any useful model must beat this."""

    name = "always the most common answer"

    def __init__(self, items):
        self.label = Counter(i["label"] for i in items).most_common(1)[0][0]

    def answer(self, prompt, texts):
        return [(self.label, None)] * len(texts)


class WordCounts:
    """Naive Bayes: a 1960s method that learns which words go with which label."""

    name = "simple word counts (naive Bayes)"

    def __init__(self, items):
        self.counts, self.items = {}, Counter(i["label"] for i in items)
        for i in items:
            self.counts.setdefault(i["label"], Counter()).update(self._words(i["text"]))
        self.vocab = set().union(*self.counts.values())

    @staticmethod
    def _words(text):
        return set(re.findall(r"[a-z]+", text.lower()))

    def answer(self, prompt, texts):
        out = []
        for t in texts:
            words = self._words(t) & self.vocab
            score = {label: math.log(self.items[label]) + sum(math.log((c[w] + 1) / (self.items[label] + 2)) for w in words)
                     for label, c in self.counts.items()}
            top = max(score.values())
            share = {k: math.exp(v - top) for k, v in score.items()}
            best = max(share, key=share.get)
            out.append((best, share[best] / sum(share.values())))
        return out
