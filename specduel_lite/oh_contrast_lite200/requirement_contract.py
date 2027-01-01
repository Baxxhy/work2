"""Canonical, immutable normative input. Planner aliases do not create obligations."""
from dataclasses import dataclass
import json
from evidence import compact, digest

@dataclass(frozen=True)
class Contract:
    blob: str
    sha: str

    @classmethod
    def freeze(cls, requirement, initial):
        items = []
        for i, raw in enumerate(initial['obligations'], 1):
            quote = raw['quote']
            if not quote.strip() or quote not in requirement:
                raise ValueError('unanchored obligation')
            oid = f'O{i}'
            def field(key):
                return raw.get(key, '').strip() or 'Unknown'
            items.append(dict(obligation_id=oid, original_requirement_quote=quote,
                precondition=field('precondition'), required_behavior=field('must'),
                forbidden_behavior=field('forbidden_behavior'),
                unspecified_behavior=field('unspecified_behavior'),
                observable_evidence=field('observable'), id=oid, quote=quote,
                must=field('must'), contrast=field('contrast')))
        if not items:
            raise ValueError('empty contract')
        blob = compact(dict(requirement=requirement, obligations=items, freedom=initial['freedom']))
        return cls(blob, digest(blob))

    def get(self):
        if digest(self.blob) != self.sha:
            raise ValueError('contract drift')
        return json.loads(self.blob)

    @property
    def quotes(self):
        return {x['id']:x['quote'] for x in self.get()['obligations']}
