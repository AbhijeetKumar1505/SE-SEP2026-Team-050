import { useState } from 'react'
import { Alert, Button, Form } from 'react-bootstrap'
import { useForm } from 'react-hook-form'
import { Link } from 'react-router-dom'
import { requestPasswordReset } from '../../api/auth'
import AuthLayout from '../../components/AuthLayout'
import Field from '../../components/Field'
import { EMAIL, required } from '../../utils/rules'
import ProgressButton from '../../components/ProgressButton'

export default function ForgotPassword() {
  const [sent, setSent] = useState(null) // the email the link was sent to
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting, isSubmitSuccessful },
  } = useForm()

  return (
    <AuthLayout
      action={
        <Button as={Link} to="/login" variant="outline-primary">
          Log in
        </Button>
      }
    >
      <h1 className="h3">Forgot password?</h1>
      <p className="text-muted mb-4">Enter your institute email address and we’ll send you instructions to reset your password.</p>
      {sent ? (
        <Alert variant="success" className="mb-0">
          If an account exists for {sent}, a reset link is on its way. It can take a few minutes to arrive, and it works once, for one hour.
        </Alert>
      ) : (
        <Form onSubmit={handleSubmit(async ({ email }) => setSent(await requestPasswordReset(email).then(() => email)))} noValidate>
          <Field
            label="Institute email"
            type="email"
            placeholder="Enter your institute email"
            error={errors.email}
            {...register('email', { ...required('Enter your email.', 120), pattern: EMAIL })}
          />
          <ProgressButton type="submit" className="w-100" busy={isSubmitting} ok={isSubmitSuccessful} busyLabel="Sending…">
            Send reset link
          </ProgressButton>
        </Form>
      )}
      <p className="text-center mt-4 mb-0">
        <Link to="/login" className="fw-semibold text-decoration-none">
          ← Back to log in
        </Link>
      </p>
    </AuthLayout>
  )
}
