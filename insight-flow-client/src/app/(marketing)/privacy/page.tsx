import type { Metadata } from "next"

import { LegalDoc } from "@/features/marketing/components/legal-doc"
import { siteConfig } from "@/config/site"

export const metadata: Metadata = {
  title: `Privacy Policy · ${siteConfig.name}`,
  description: `How ${siteConfig.name} collects and uses your information.`,
}

export default function PrivacyPage() {
  return (
    <LegalDoc title="Privacy Policy" updated="November 21, 2026">
      <p>
        This Privacy Policy explains how {siteConfig.name} (“we”, “us”) handles
        information when you use our website and product. Replace the
        placeholder operator details below with your legal entity before
        production launch.
      </p>

      <h2>Who we are</h2>
      <p>
        Operator: {siteConfig.legal.operatorName}
        <br />
        Contact:{" "}
        <a
          href={`mailto:${siteConfig.legal.contactEmail}`}
          className="text-foreground underline-offset-4 hover:underline"
        >
          {siteConfig.legal.contactEmail}
        </a>
      </p>

      <h2>Information we collect</h2>
      <ul>
        <li>Account details you provide (name, email, password).</li>
        <li>Files and questions you upload or enter for analysis.</li>
        <li>
          Technical logs needed to operate the service (for example IP, device,
          and error diagnostics).
        </li>
      </ul>

      <h2>How we use information</h2>
      <ul>
        <li>To create and secure your account.</li>
        <li>To run analysis on documents you choose to process.</li>
        <li>To improve reliability, prevent abuse, and support you.</li>
      </ul>

      <h2>Cookies</h2>
      <p>
        We use essential cookies for authentication and session security. We do
        not currently use Google Analytics or other advertising trackers. If we
        add analytics later, we will update this policy and obtain consent where
        required.
      </p>

      <h2>Sharing</h2>
      <p>
        We do not sell your personal information. We may use infrastructure
        providers (hosting, email, storage, LLM APIs) strictly to operate the
        product under appropriate safeguards.
      </p>

      <h2>Retention</h2>
      <p>
        We keep account and analysis data while your account is active and as
        needed for security, legal, and operational purposes. You may request
        deletion by contacting us.
      </p>

      <h2>Your rights</h2>
      <p>
        Depending on your location, you may have rights to access, correct,
        delete, or export your personal data. Contact us at the email above to
        exercise these rights.
      </p>

      <h2>Changes</h2>
      <p>
        We may update this policy from time to time. The “Last updated” date
        above will change when we do.
      </p>
    </LegalDoc>
  )
}
