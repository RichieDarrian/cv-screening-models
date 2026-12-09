"""Anonymisation must hide personal data but keep skills, tools and dates."""
from cvmodel.preprocessing import anonymize, looks_like_person

CV = """collin huang
contact information:
* phone: (123) 456-7890
* email: collin.huang@email.com

technical skills:
* programming languages: java, python, c++, javascript
* operating systems: windows, linux, macos
* development tools: git, jenkins, docker, kubernetes

education:
* bachelor of science in computer science, xyz university (2015-2019)

projects:
* designed and implemented a caching system using Java and Redis

certifications/awards:
* Certified Java Developer, Oracle Corporation (2019)
* Advisor: Dr. Jane Smith
"""


def test_personal_data_is_masked():
    out = anonymize(CV)
    assert "collin" not in out.lower() and "huang" not in out.lower()
    assert "456-7890" not in out and "([TELEPON]" not in out
    assert "[EMAIL]" in out
    assert "Jane Smith" not in out


def test_skills_and_dates_are_kept():
    out = anonymize(CV)
    for word in ["java", "c++", "macos", "jenkins", "docker", "Java and Redis", "Certified Java Developer", "(2015-2019)"]:
        assert word in out, word


def test_person_check_uses_the_name_lexicon():
    assert looks_like_person("Jane Smith")
    assert not looks_like_person("Java")
    assert not looks_like_person("Cassandra")
