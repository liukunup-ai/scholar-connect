import uuid

from sqlmodel import Field, SQLModel


class GroupMemberLink(SQLModel, table=True):
    __tablename__ = "group_member_link"

    group_id: uuid.UUID = Field(foreign_key="groups.id", primary_key=True)
    member_id: uuid.UUID = Field(foreign_key="users.id", primary_key=True)


class PaperAuthorLink(SQLModel, table=True):
    __tablename__ = "paper_author_link"

    paper_id: uuid.UUID = Field(foreign_key="papers.id", primary_key=True)
    author_id: uuid.UUID = Field(foreign_key="authors.id", primary_key=True)


class PaperCategoryLink(SQLModel, table=True):
    __tablename__ = "paper_category_link"

    paper_id: uuid.UUID = Field(foreign_key="papers.id", primary_key=True)
    category_id: uuid.UUID = Field(foreign_key="categories.id", primary_key=True)
