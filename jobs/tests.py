
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile

from accounts.models import UserRole
from companies.models import CompanyProfile

from .models import (
    Job,
    SavedJob,
    JobApplication,
    CandidateProfile,
)


User = get_user_model()


class JobVistaTests(TestCase):

    def setUp(self):
        # Candidate user
        self.candidate = User.objects.create_user(
            username="testcandidate",
            email="candidate@example.com",
            password="TestPassword123!"
        )

        UserRole.objects.create(
            user=self.candidate,
            role="Candidate"
        )

        # Recruiter user
        self.recruiter = User.objects.create_user(
            username="testrecruiter",
            email="recruiter@example.com",
            password="TestPassword123!"
        )

        UserRole.objects.create(
            user=self.recruiter,
            role="Recruiter"
        )

        # User having both roles
        self.dual_user = User.objects.create_user(
            username="testdual",
            email="dual@example.com",
            password="TestPassword123!"
        )

        UserRole.objects.create(
            user=self.dual_user,
            role="Candidate"
        )

        UserRole.objects.create(
            user=self.dual_user,
            role="Recruiter"
        )

        # Approved recruiter company
        self.company = CompanyProfile.objects.create(
            owner=self.recruiter,
            company_name="Test Company",
            verification_status="Approved"
        )

        # Public job
        self.job = Job.objects.create(
            posted_by=self.recruiter,
            company="Test Company",
            title="Python Developer",
            location="Indore",
            salary="30000",
            experience="1-2 Years",
            description="Python development job",
            responsibilities="Develop applications",
            skills="Python, Django",
            qualification="BCA"
        )

    # JOB LIST TESTS

    def test_job_list_page_opens_for_candidate(self):
        self.client.login(
            username="testcandidate",
            password="TestPassword123!"
        )

        response = self.client.get(reverse("job_list"))

        self.assertEqual(response.status_code, 200)

    def test_job_list_redirects_unauthenticated_user(self):
        response = self.client.get(reverse("job_list"))

        self.assertEqual(response.status_code, 302)

    def test_approved_company_job_is_visible(self):
        self.client.login(
            username="testcandidate",
            password="TestPassword123!"
        )

        response = self.client.get(reverse("job_list"))

        self.assertContains(response, "Python Developer")

    # CANDIDATE PERMISSION TESTS

    def test_candidate_can_open_saved_jobs(self):
        self.client.login(
            username="testcandidate",
            password="TestPassword123!"
        )

        response = self.client.get(reverse("saved_jobs"))

        self.assertEqual(response.status_code, 200)

    def test_recruiter_cannot_open_saved_jobs(self):
        self.client.login(
            username="testrecruiter",
            password="TestPassword123!"
        )

        response = self.client.get(reverse("saved_jobs"))

        self.assertEqual(response.status_code, 302)

    def test_dual_role_user_cannot_open_saved_jobs(self):
        self.client.login(
            username="testdual",
            password="TestPassword123!"
        )

        response = self.client.get(reverse("saved_jobs"))

        self.assertEqual(response.status_code, 302)

    # RECRUITER PERMISSION TESTS

    def test_recruiter_can_open_dashboard(self):
        self.client.login(
            username="testrecruiter",
            password="TestPassword123!"
        )

        response = self.client.get(
            reverse("recruiter_dashboard")
        )

        self.assertEqual(response.status_code, 200)

    def test_candidate_cannot_open_recruiter_dashboard(self):
        self.client.login(
            username="testcandidate",
            password="TestPassword123!"
        )

        response = self.client.get(
            reverse("recruiter_dashboard")
        )

        self.assertEqual(response.status_code, 302)

    # SAVED JOB TESTS

    def test_candidate_can_save_job(self):
        self.client.login(
            username="testcandidate",
            password="TestPassword123!"
        )

        response = self.client.post(
            reverse(
                "toggle_saved_job",
                kwargs={"job_id": self.job.id}
            )
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            SavedJob.objects.filter(
                user=self.candidate,
                job=self.job
            ).exists()
        )

    def test_candidate_can_remove_saved_job(self):
        SavedJob.objects.create(
            user=self.candidate,
            job=self.job
        )

        self.client.login(
            username="testcandidate",
            password="TestPassword123!"
        )

        self.client.post(
            reverse(
                "toggle_saved_job",
                kwargs={"job_id": self.job.id}
            )
        )

        self.assertFalse(
            SavedJob.objects.filter(
                user=self.candidate,
                job=self.job
            ).exists()
        )

    def test_get_request_does_not_save_job(self):
        self.client.login(
            username="testcandidate",
            password="TestPassword123!"
        )

        self.client.get(
            reverse(
                "toggle_saved_job",
                kwargs={"job_id": self.job.id}
            )
        )

        self.assertFalse(
            SavedJob.objects.filter(
                user=self.candidate,
                job=self.job
            ).exists()
        )

    def test_second_toggle_request_removes_saved_job(self):
        SavedJob.objects.create(
            user=self.candidate,
            job=self.job
        )

        self.client.login(
            username="testcandidate",
            password="TestPassword123!"
        )

        self.client.post(
            reverse(
                "toggle_saved_job",
                kwargs={"job_id": self.job.id}
            )
        )

        self.assertEqual(
            SavedJob.objects.filter(
                user=self.candidate,
                job=self.job
            ).count(),
            0
        )


class ResumeSecurityTests(TransactionTestCase):

    def setUp(self):
        self._responses = []

        self.candidate = User.objects.create_user(
            username="resume_candidate",
            email="candidate@test.com",
            password="TestPassword123!"
        )

        self.other_candidate = User.objects.create_user(
            username="other_candidate",
            email="other@test.com",
            password="TestPassword123!"
        )

        self.recruiter = User.objects.create_user(
            username="resume_recruiter",
            email="recruiter@test.com",
            password="TestPassword123!"
        )

        self.other_recruiter = User.objects.create_user(
            username="other_recruiter",
            email="otherrecruiter@test.com",
            password="TestPassword123!"
        )

        self.admin = User.objects.create_superuser(
            username="resume_admin",
            email="admin@test.com",
            password="TestPassword123!"
        )

        self.job = Job.objects.create(
            posted_by=self.recruiter,
            company="Test Company",
            title="Python Developer",
            location="Indore",
            salary="30000",
            experience="1 Year",
            description="Test job",
            responsibilities="Development",
            skills="Python",
            qualification="BCA"
        )

        self.application = JobApplication.objects.create(
            user=self.candidate,
            job=self.job,
            full_name="Test Candidate",
            email="candidate@test.com",
            phone="9876543210",
            resume=SimpleUploadedFile(
                "test_resume.pdf",
                b"%PDF-1.4 test resume",
                content_type="application/pdf"
            )
        )

        self.profile = CandidateProfile.objects.create(
            user=self.candidate,
            resume=SimpleUploadedFile(
                "profile_resume.pdf",
                b"%PDF-1.4 profile resume",
                content_type="application/pdf"
            )
        )

    def get_and_track_response(self, url):
        response = self.client.get(url)
        self._responses.append(response)
        return response

    def tearDown(self):
        # Close all FileResponse objects.
        for response in self._responses:
            response.close()

        # Delete test files from storage.
        if self.application.resume:
            self.application.resume.delete(save=False)

        if self.profile.resume:
            self.profile.resume.delete(save=False)

        super().tearDown()

    # APPLICATION RESUME TESTS

    def test_candidate_can_open_own_application_resume(self):
        self.client.force_login(self.candidate)

        response = self.get_and_track_response(
            reverse("application_resume", args=[self.application.id])
        )

        self.assertEqual(response.status_code, 200)

    def test_other_candidate_cannot_open_application_resume(self):
        self.client.force_login(self.other_candidate)

        response = self.get_and_track_response(
            reverse("application_resume", args=[self.application.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_job_recruiter_can_open_application_resume(self):
        self.client.force_login(self.recruiter)

        response = self.get_and_track_response(
            reverse("application_resume", args=[self.application.id])
        )

        self.assertEqual(response.status_code, 200)

    def test_other_recruiter_cannot_open_application_resume(self):
        self.client.force_login(self.other_recruiter)

        response = self.get_and_track_response(
            reverse("application_resume", args=[self.application.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_admin_can_open_application_resume(self):
        self.client.force_login(self.admin)

        response = self.get_and_track_response(
            reverse("application_resume", args=[self.application.id])
        )

        self.assertEqual(response.status_code, 200)

    def test_anonymous_user_cannot_open_application_resume(self):
        response = self.get_and_track_response(
            reverse("application_resume", args=[self.application.id])
        )

        self.assertEqual(response.status_code, 302)

    # CANDIDATE PROFILE RESUME TESTS

    def test_candidate_can_open_own_profile_resume(self):
        self.client.force_login(self.candidate)

        response = self.get_and_track_response(
            reverse("candidate_resume", args=[self.profile.id])
        )

        self.assertEqual(response.status_code, 200)

    def test_other_candidate_cannot_open_profile_resume(self):
        self.client.force_login(self.other_candidate)

        response = self.get_and_track_response(
            reverse("candidate_resume", args=[self.profile.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_admin_can_open_candidate_profile_resume(self):
        self.client.force_login(self.admin)

        response = self.get_and_track_response(
            reverse("candidate_resume", args=[self.profile.id])
        )

        self.assertEqual(response.status_code, 200)

    def test_anonymous_user_cannot_open_profile_resume(self):
        response = self.get_and_track_response(
            reverse("candidate_resume", args=[self.profile.id])
        )

        self.assertEqual(response.status_code, 302)
