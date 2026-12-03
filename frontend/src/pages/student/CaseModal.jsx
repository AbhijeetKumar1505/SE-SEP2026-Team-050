import { useState } from 'react'
import { Alert, Form } from 'react-bootstrap'
import { useForm } from 'react-hook-form'
import Field from '../../components/Field'
import FormModal from '../../components/FormModal'
import { CASE_TYPES } from '../../constants/student'
import { showApiErrors } from '../../utils/apiErrors'
import { required } from '../../utils/rules'

const REASON_MIN = 30 // the API refuses less than 30 characters
// The API's field names, and the form fields they belong to.
const API_FIELDS = { case_type: 'request', details: 'reason' }

// S7: ask IIC to change or end the mentorship. IIC decides.
export default function CaseModal({ show, onClose, onSave }) {
  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors, isSubmitting },
  } = useForm()
  const [formError, setFormError] = useState('')
  // A refusal from the API is shown in the modal: field errors under their fields, anything else
  // (such as "This mentorship already has an open case.") above them. The modal stays open.
  const submit = async ({ request, reason }) => {
    setFormError('')
    try {
      await onSave(request, reason.trim())
    } catch (error) {
      setFormError(showApiErrors(error, setError, API_FIELDS))
      return
    }
    onClose()
  }
  return (
    <FormModal
      show={show}
      title="Change or end mentorship"
      submitLabel="Send to IIC"
      variant="danger"
      busy={isSubmitting}
      onClose={onClose}
      onExited={() => {
        reset()
        setFormError('')
      }}
      onSubmit={handleSubmit(submit)}
    >
      {formError && <Alert variant="danger">{formError}</Alert>}
      <p className="text-muted">IIC will review your request and decide. Your mentor isn’t notified until then.</p>
      {CASE_TYPES.map((t, i) => (
        <Form.Check
          key={t}
          type="radio"
          id={`case-${i}`}
          label={t}
          value={t}
          {...register('request', { required: 'Choose what you’d like to do.' })}
        />
      ))}
      {errors.request && <div className="text-danger small mt-1">{errors.request.message}</div>}
      <Field
        label="Tell IIC what happened"
        as="textarea"
        rows={3}
        className="mt-3"
        error={errors.reason}
        {...register('reason', {
          ...required('Tell IIC what happened.', 500),
          minLength: { value: REASON_MIN, message: `Please give at least ${REASON_MIN} characters.` },
        })}
      />
    </FormModal>
  )
}
