class Course:
    def __init__(self, id, title, code, instructor_id):
        self.id = id
        self.title = title
        self.code = code
        self.instructor_id = instructor_id

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "code": self.code,
            "instructor_id": self.instructor_id
        }