from models.supplier_profile import SupplierProfile


class TrustEngine:

    def calculate_score(self, supplier: SupplierProfile) -> int:

        score = 0

        score += self.score_identity(supplier)
        score += self.score_business(supplier)
        score += self.score_compliance(supplier)
        score += self.score_digital_presence(supplier)
        score += self.score_capability(supplier)

        return min(score, 100)

    def score_identity(self, supplier: SupplierProfile) -> int:

        score = 0

        if supplier.website:
            score += 20

        if supplier.email:
            score += 10

        if supplier.phone:
            score += 10

        if supplier.address:
            score += 10

        return score

    def score_business(self, supplier: SupplierProfile) -> int:

        score = 0

        if supplier.summary:
            score += 10

        if supplier.years_in_business:
            if supplier.years_in_business >= 10:
                score += 10
            elif supplier.years_in_business >= 5:
                score += 5

        return score

    def score_compliance(self, supplier: SupplierProfile) -> int:

        score = 0

        if supplier.certifications:
            score += min(len(supplier.certifications) * 5, 10)

        return score

    def score_digital_presence(self, supplier: SupplierProfile) -> int:

        score = 0

        if supplier.social_links:
            score += 5

        return score

    def score_capability(self, supplier: SupplierProfile) -> int:

        score = 0

        if supplier.products:
            score += 10

        if supplier.services:
            score += 10

        if supplier.manufacturing:
            score += 3

        if supplier.exports:
            score += 2

        return score