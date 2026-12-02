import unittest

from model.membership_basis import MembershipBasis


class TestMembershipBasis(unittest.TestCase):

    def test_has_exactly_the_agreed_bases(self):
        self.assertEqual(["GAME_LOG", "ROSTER"], [basis.name for basis in MembershipBasis])

    def test_the_value_of_each_basis_is_its_name(self):
        for basis in MembershipBasis:
            with self.subTest(basis=basis):
                self.assertEqual(basis.name, basis.value)

    def test_can_be_built_from_its_stored_value(self):
        for basis in MembershipBasis:
            with self.subTest(basis=basis):
                self.assertIs(basis, MembershipBasis(basis.value))


if __name__ == "__main__":
    unittest.main()
