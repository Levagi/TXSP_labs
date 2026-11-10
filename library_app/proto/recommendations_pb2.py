# -*- coding: utf-8 -*-
# Generated from recommendations.proto. Do not edit message definitions by hand.
"""Protocol Buffers messages for the library recommendation service."""
from google.protobuf import descriptor_pool as _descriptor_pool
from google.protobuf.internal import builder as _builder

DESCRIPTOR = _descriptor_pool.Default().AddSerializedFile(b'\n\'library_app/proto/recommendations.proto\x12\x1alibrary.recommendations.v1"\x8c\x01\n\rBookCandidate\x12\x17\n\x07book_id\x18\x01 \x01(\x03R\x06bookId\x12\x14\n\x05title\x18\x02 \x01(\tR\x05title\x12!\n\x0cauthor_names\x18\x03 \x03(\tR\x0bauthorNames\x12)\n\x10publication_year\x18\x04 \x01(\x05R\x0fpublicationYear"\xf7\x01\n\x15RecommendBooksRequest\x12\x1b\n\treader_id\x18\x01 \x01(\x03R\x08readerId\x12*\n\x11borrowed_book_ids\x18\x02 \x03(\x03R\x0fborrowedBookIds\x124\n\x16preferred_author_names\x18\x03 \x03(\tR\x14preferredAuthorNames\x12I\n\ncandidates\x18\x04 \x03(\x0b2).library.recommendations.v1.BookCandidateR\ncandidates\x12\x14\n\x05limit\x18\x05 \x01(\rR\x05limit"\xbf\x01\n\x12BookRecommendation\x12\x17\n\x07book_id\x18\x01 \x01(\x03R\x06bookId\x12\x14\n\x05title\x18\x02 \x01(\tR\x05title\x12!\n\x0cauthor_names\x18\x03 \x03(\tR\x0bauthorNames\x12)\n\x10publication_year\x18\x04 \x01(\x05R\x0fpublicationYear\x12\x14\n\x05score\x18\x05 \x01(\x01R\x05score\x12\x16\n\x06reason\x18\x06 \x01(\tR\x06reason"\xa9\x01\n\x16RecommendBooksResponse\x12\x1b\n\treader_id\x18\x01 \x01(\x03R\x08readerId\x12X\n\x0frecommendations\x18\x02 \x03(\x0b2..library.recommendations.v1.BookRecommendationR\x0frecommendations\x12\x18\n\x07message\x18\x03 \x01(\tR\x07message2\x90\x01\n\x15RecommendationService\x12w\n\x0eRecommendBooks\x121.library.recommendations.v1.RecommendBooksRequest\x1a2.library.recommendations.v1.RecommendBooksResponseb\x06proto3')
_builder.BuildMessageAndEnumDescriptors(DESCRIPTOR, globals())
_builder.BuildTopDescriptorsAndMessages(
    DESCRIPTOR, "library_app.proto.recommendations_pb2", globals()
)
