import type { Metadata } from "next"

import { LegalDoc } from "@/features/marketing/components/legal-doc"
import { siteConfig } from "@/config/site"

export const metadata: Metadata = {
  title: `Terms of Service · ${siteConfig.name}`,
  description: `Terms for using ${siteConfig.name}.`,
}

export default function TermsPage() {
  return (
    <LegalDoc title="Terms of Service" updated="November 21, 2026">
      <p>
        These Terms of Service govern access to {siteConfig.name}. By creating
        an account or using the product, you agree to these terms. Replace
        placeholder operator and jurisdiction details before production launch.
      </p>

      <h2>The service</h2>
      <p>
        {siteConfig.name} provides AI-assisted analysis of data you upload
        (currently CSV analysis and native-PDF Q&A). Features may change as the
        product evolves.
        Outputs are assistive and may contain errors. You remain responsible for
        how you use results.
      </p>

      <h2>Accounts</h2>
      <ul>
        <li>You must provide accurate registration information.</li>
        <li>You are responsible for activity under your account.</li>
        <li>
          Do not attempt unauthorized access, disrupt the service, or misuse
          others’ data.
        </li>
      </ul>

      <h2>Your content</h2>
      <p>
        You retain ownership of files and prompts you submit. You grant us a
        limited license to process that content solely to provide the service.
        Do not upload content you lack rights to process.
      </p>

      <h2>Acceptable use</h2>
      <p>
        You may not use the service for unlawful purposes, to infringe others’
        rights, or to probe/attack systems beyond your authorized use of this
        product.
      </p>

      <h2>Disclaimers</h2>
      <p>
        The service is provided “as is” without warranties of uninterrupted
        availability, accuracy of AI outputs, or fitness for a particular
        purpose, to the fullest extent permitted by law.
      </p>

      <h2>Limitation of liability</h2>
      <p>
        To the fullest extent permitted by law, {siteConfig.name} and its
        operator are not liable for indirect, incidental, or consequential
        damages arising from use of the service.
      </p>

      <h2>Termination</h2>
      <p>
        We may suspend or terminate access for violations of these terms or to
        protect the service. You may stop using the product at any time.
      </p>

      <h2>Governing law</h2>
      <p>
        These terms are governed by the laws of {siteConfig.legal.jurisdiction},
        without regard to conflict-of-law rules. Operator:{" "}
        {siteConfig.legal.operatorName}. Contact:{" "}
        <a
          href={`mailto:${siteConfig.legal.contactEmail}`}
          className="text-foreground underline-offset-4 hover:underline"
        >
          {siteConfig.legal.contactEmail}
        </a>
        .
      </p>

      <h2>Changes</h2>
      <p>
        We may update these terms. Continued use after changes become effective
        constitutes acceptance of the updated terms.
      </p>
    </LegalDoc>
  )
}
