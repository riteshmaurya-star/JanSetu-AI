import { Link } from "react-router-dom";
import {
  FileText,
  Cpu,
  CheckCircle,
  Waypoints,
  ArrowRight,
  Construction,
  Droplets,
  Zap,
  Trash2,
  ShieldCheck,
  Lock,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";

const steps = [
  {
    icon: <FileText className="h-8 w-8" />,
    title: "Submit Your Grievance",
    description:
      "Describe your issue and optionally upload photos. Our system accepts complaints across multiple civic categories.",
  },
  {
    icon: <Cpu className="h-8 w-8" />,
    title: "AI-Powered Analysis",
    description:
      "Our AI automatically categorizes your complaint, assesses its priority, and routes it to the right department.",
  },
  {
    icon: <CheckCircle className="h-8 w-8" />,
    title: "Track & Resolve",
    description:
      "Follow your complaint through every stage — from submission to resolution — with full transparency.",
  },
];

const categories = [
  {
    icon: <Construction className="h-6 w-6" />,
    name: "Road & Infrastructure",
    description: "Potholes, broken roads, damaged bridges, construction issues",
  },
  {
    icon: <Droplets className="h-6 w-6" />,
    name: "Water Supply",
    description: "Water shortage, contamination, pipeline leaks, supply interruptions",
  },
  {
    icon: <Zap className="h-6 w-6" />,
    name: "Electricity",
    description: "Power outages, faulty lines, streetlight issues, billing problems",
  },
  {
    icon: <Trash2 className="h-6 w-6" />,
    name: "Sanitation",
    description: "Waste management, drainage, sewage, public cleanliness",
  },
  {
    icon: <ShieldCheck className="h-6 w-6" />,
    name: "Public Safety",
    description: "Unsafe structures, missing signage, security concerns",
  },
];

export default function Landing() {
  const { user } = useAuth();

  return (
    <div className="bg-white">
      {/* ─── Hero ───────────────────────────────────────────────────────── */}
      <section className="relative overflow-hidden bg-gradient-to-br from-indigo-600 via-indigo-700 to-purple-800">
        {/* Decorative blobs */}
        <div className="pointer-events-none absolute -left-40 -top-40 h-96 w-96 rounded-full bg-indigo-500/30 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-40 -right-40 h-96 w-96 rounded-full bg-purple-500/30 blur-3xl" />

        <div className="relative mx-auto max-w-7xl px-4 py-24 sm:px-6 sm:py-32 lg:px-8 lg:py-40">
          <div className="mx-auto max-w-3xl text-center">
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-4 py-1.5 text-sm text-indigo-100 backdrop-blur">
              <Waypoints className="h-4 w-4" />
              Connecting Citizens with Solutions
            </div>

            <h1 className="text-balance text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-6xl">
              AI-Powered Smart
              <br />
              <span className="bg-gradient-to-r from-emerald-300 to-cyan-300 bg-clip-text text-transparent">
                Grievance Redressal
              </span>
            </h1>

            <p className="mx-auto mt-6 max-w-2xl text-lg leading-relaxed text-indigo-100">
              Submit civic complaints effortlessly. Our AI categorizes, prioritizes, and routes
              your grievance to the right department — bringing transparency and speed to public
              service delivery.
            </p>

            <div className="mt-10 flex flex-col items-center justify-center gap-4 sm:flex-row">
              {user ? (
                <Link
                  to={
                    user.role === "admin"
                      ? "/admin"
                      : user.role === "officer"
                        ? "/officer"
                        : "/dashboard"
                  }
                  className="inline-flex items-center gap-2 rounded-xl bg-white px-8 py-3.5 text-base font-semibold text-indigo-700 shadow-lg transition-all hover:bg-indigo-50 hover:shadow-xl"
                >
                  Go to Dashboard
                  <ArrowRight className="h-4 w-4" />
                </Link>
              ) : (
                <>
                  <Link
                    to="/register"
                    className="inline-flex items-center gap-2 rounded-xl bg-white px-8 py-3.5 text-base font-semibold text-indigo-700 shadow-lg transition-all hover:bg-indigo-50 hover:shadow-xl"
                  >
                    Get Started
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                  <Link
                    to="/login"
                    className="inline-flex items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-8 py-3.5 text-base font-semibold text-white backdrop-blur transition-all hover:bg-white/20"
                  >
                    Sign In
                  </Link>
                </>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* ─── How It Works ───────────────────────────────────────────────── */}
      <section className="bg-gray-50 py-20 sm:py-28">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold tracking-tight text-gray-900 sm:text-4xl">
              How It Works
            </h2>
            <p className="mt-4 text-lg text-gray-600">
              Three simple steps from complaint to resolution.
            </p>
          </div>

          <div className="mt-16 grid gap-8 sm:grid-cols-3">
            {steps.map((step, i) => (
              <div key={i} className="relative flex flex-col items-center text-center">
                <div className="mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-100 text-indigo-600">
                  {step.icon}
                </div>
                <div className="mb-2 flex h-7 w-7 items-center justify-center rounded-full bg-indigo-600 text-xs font-bold text-white">
                  {i + 1}
                </div>
                <h3 className="text-lg font-semibold text-gray-900">{step.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-gray-600">
                  {step.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ─── Categories ─────────────────────────────────────────────────── */}
      <section className="py-20 sm:py-28">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold tracking-tight text-gray-900 sm:text-4xl">
              Supported Categories
            </h2>
            <p className="mt-4 text-lg text-gray-600">
              We handle grievances across essential civic domains.
            </p>
          </div>

          <div className="mt-16 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {categories.map((cat) => (
              <div
                key={cat.name}
                className="group rounded-xl border border-gray-200 bg-white p-6 shadow-sm transition-all hover:border-indigo-200 hover:shadow-md"
              >
                <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 transition-colors group-hover:bg-indigo-100">
                  {cat.icon}
                </div>
                <h3 className="text-base font-semibold text-gray-900">{cat.name}</h3>
                <p className="mt-1 text-sm text-gray-500">{cat.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ─── Privacy ────────────────────────────────────────────────────── */}
      <section className="bg-gray-50 py-20 sm:py-28">
        <div className="mx-auto max-w-3xl px-4 text-center sm:px-6 lg:px-8">
          <div className="mx-auto mb-6 flex h-16 w-16 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-600">
            <Lock className="h-8 w-8" />
          </div>
          <h2 className="text-3xl font-bold tracking-tight text-gray-900 sm:text-4xl">
            Your Privacy Matters
          </h2>
          <p className="mt-4 text-lg leading-relaxed text-gray-600">
            All personal data is handled securely. We use industry-standard encryption for data
            at rest and in transit. Your grievance details are only shared with authorized
            officers handling your case. We never sell or share your data with third parties.
          </p>
        </div>
      </section>

      {/* ─── CTA ────────────────────────────────────────────────────────── */}
      {!user && (
        <section className="bg-indigo-600 py-16">
          <div className="mx-auto max-w-4xl px-4 text-center sm:px-6 lg:px-8">
            <h2 className="text-2xl font-bold text-white sm:text-3xl">
              Ready to make your voice heard?
            </h2>
            <p className="mt-3 text-lg text-indigo-100">
              Join JanSetu AI and submit your first complaint in minutes.
            </p>
            <Link
              to="/register"
              className="mt-8 inline-flex items-center gap-2 rounded-xl bg-white px-8 py-3.5 text-base font-semibold text-indigo-700 shadow-lg transition-all hover:bg-indigo-50"
            >
              Create Free Account
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </section>
      )}

      {/* ─── Footer ─────────────────────────────────────────────────────── */}
      <footer className="border-t border-gray-200 bg-white py-8">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-3 px-4 text-sm text-gray-500 sm:flex-row sm:px-6 lg:px-8">
          <div className="flex items-center gap-2">
            <Waypoints className="h-4 w-4 text-indigo-500" />
            <span className="font-medium text-gray-700">JanSetu AI</span>
          </div>
          <span>Built with transparency and accountability in mind.</span>
        </div>
      </footer>
    </div>
  );
}
