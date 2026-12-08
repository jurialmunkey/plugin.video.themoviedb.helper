import re
from jurialmunkey.ftools import cached_property


class PVRTitleParser:
    """
    Strips a trailing (year) and separates a trailing season/episode marker from a PVR title
    e.g. "Judge Judy S3 Ep. 85" or "Terminator 2 (1992)"
    """

    year_pattern = re.compile(r'\s*[(\[](?:19|20)\d{2}[)\]]\s*$')

    season_episode_patterns = (
        re.compile(
            r'\s*[-:|,]?\s*\bS(?:eason)?\.?\s*(?P<season>\d{1,4})'
            r'\s*[,.:-]?\s*E(?:p(?:isode)?)?\.?\s*(?P<episode>\d{1,5})\s*$',
            re.IGNORECASE,
        ),
        re.compile(
            r'\s*[-:|,]?\s*\b(?P<season>\d{1,2})x(?P<episode>\d{1,4})\s*$',
            re.IGNORECASE,
        ),
    )

    def __init__(self, title):
        self.title = title or ''

    @cached_property
    def year_match(self):
        return self.get_year_match()

    def get_year_match(self):
        return self.year_pattern.search(self.title)

    @cached_property
    def title_without_year(self):
        return self.get_title_without_year()

    def get_title_without_year(self):
        return self.title[:self.year_match.start()] if self.year_match else self.title

    @cached_property
    def season_episode_match(self):
        return self.get_season_episode_match()

    def get_season_episode_match(self):
        matches = (
            pattern.search(self.title_without_year)
            for pattern in self.season_episode_patterns
        )
        return next(
            (
                match
                for match in matches
                if match
            ),
            None,
        )

    @cached_property
    def title_stripped(self):
        return self.get_title_stripped()

    def get_title_stripped(self):
        title = self.title_without_year
        title = title[:self.season_episode_match.start()] if self.season_episode_match else title
        return title.strip()

    @cached_property
    def is_parsed(self):
        """Details are only separated when a title remains after removing them."""
        return bool(self.title_stripped)

    @cached_property
    def query(self):
        return self.get_query()

    def get_query(self):
        return self.title_stripped if self.is_parsed else self.title

    @cached_property
    def season(self):
        return self.get_season_episode_value('season')

    @cached_property
    def episode(self):
        return self.get_season_episode_value('episode')

    def get_season_episode_value(self, key):
        if not self.is_parsed or not self.season_episode_match:
            return
        return f'{int(self.season_episode_match[key])}'
