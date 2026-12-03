"""RAG 测试：切块、索引、检索、问答。"""
import pytest

from meetings.ai.chunking import split_into_chunks
from meetings.models import Meeting
from meetings.qa import answer_question
from meetings.retrieval import index_meeting, search_chunks


def test_chunking_short_text_is_single_chunk():
    assert split_into_chunks("hello world", chunk_size=100, overlap=10) == ["hello world"]


def test_chunking_long_text_overlaps_and_covers_everything():
    text = " ".join(f"word{i}." for i in range(500))
    chunks = split_into_chunks(text, chunk_size=200, overlap=40)
    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)
    assert chunks[0].startswith("word0.")
    assert chunks[-1].endswith("word499.")


def test_chunking_rejects_bad_params():
    with pytest.raises(ValueError):
        split_into_chunks("abc", chunk_size=10, overlap=10)


@pytest.mark.django_db
def test_search_returns_most_relevant_meeting_first():
    pricing = Meeting.objects.create(title="Pricing", transcript="we will raise the price by ten percent")
    hiring = Meeting.objects.create(title="Hiring", transcript="we need to hire two backend engineers")
    index_meeting(pricing)
    index_meeting(hiring)

    results = search_chunks("raise the price", top_k=2)

    assert results[0].meeting.title == "Pricing"
    assert results[0].distance < results[1].distance


@pytest.mark.django_db
def test_index_is_idempotent():
    meeting = Meeting.objects.create(title="A", transcript="some short transcript here")
    index_meeting(meeting)
    index_meeting(meeting)
    assert meeting.chunks.count() == 1


@pytest.mark.django_db
def test_answer_question_mock_mode(settings):
    settings.AI_PROVIDER = "mock"
    meeting = Meeting.objects.create(title="Pricing", transcript="we will raise the price by ten percent")
    index_meeting(meeting)

    answer = answer_question("raise the price")

    assert answer.text.startswith("[MOCK]")
    assert answer.sources[0].meeting.title == "Pricing"


@pytest.mark.django_db
def test_answer_question_with_no_data():
    answer = answer_question("anything at all")
    assert "could not find" in answer.text
    assert answer.sources == []
