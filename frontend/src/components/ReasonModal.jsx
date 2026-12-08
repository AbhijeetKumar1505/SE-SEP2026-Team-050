import { useState } from 'react'
import { Alert, Form } from 'react-bootstrap'
import { useForm } from 'react-hook-form'
import { showApiErrors } from '../utils/apiErrors'
import { optional, required } from '../utils/rules'
import Field from './Field'
import FormModal from './FormModal'

// The API's field names, and the form fields they belong to.
const API_FIELDS = { reason: 'reason', note: 'note' }

// "Give a reason" dialog. Without `reasons` it asks for a free-text reason: onConfirm(text).
// With `reasons` it shows those options plus an optional note: onConfirm(reason, note).
// Extra props (title, submitLabel, variant) go to FormModal; children are the explanation.
// If onConfirm fails, the dialog stays open and shows why: field errors under their fields, anything
// else (such as "Only an active mentorship can be ended.") above them.
export default function ReasonModal({ show, onClose, onConfirm, reasons, noteLabel = 'Note for IIC (optional)', children, ...modalProps }) {
  const {
    register,
    handleSubmit,
    reset,
    getValues,
    setError,
    formState: { errors, isSubmitting },
  } = useForm()
  const [formError, setFormError] = useState('')
  const submit = async ({ reason, note }) => {
    setFormError('')
    try {
      await onConfirm(reason, note?.trim())
    } catch (error) {
      setFormError(showApiErrors(error, setError, API_FIELDS))
      return
    }
    onClose()
  }
  return (
    <FormModal
      show={show}
      onClose={onClose}
      onExited={() => {
        reset()
        setFormError('')
      }}
      busy={isSubmitting}
      variant="danger"
      onSubmit={handleSubmit(submit)}
      {...modalProps}
    >
      {formError && <Alert variant="danger">{formError}</Alert>}
      {children && <div className="mb-3">{children}</div>}
      {reasons ? (
        <>
          <Form.Label>Reason</Form.Label>
          {reasons.map((r, i) => (
            <Form.Check
              key={r}
              type="radio"
              id={`reason-${i}`}
              label={r}
              value={r}
              {...register('reason', { required: 'Choose a reason.' })}
            />
          ))}
          {errors.reason && <div className="text-danger small mt-1">{errors.reason.message}</div>}
          <Field
            label={noteLabel}
            as="textarea"
            rows={2}
            className="mt-3"
            error={errors.note}
            {...register('note', {
              ...optional(500),
              validate: (v) => getValues('reason') !== 'Other' || !!v.trim() || 'Add a few words for “Other”.',
            })}
          />
        </>
      ) : (
        <Field
          label="Reason"
          as="textarea"
          rows={3}
          error={errors.reason}
          {...register('reason', {
            ...required('A reason is required.', 500),
            minLength: { value: 10, message: 'Please give at least 10 characters.' },
          })}
        />
      )}
    </FormModal>
  )
}
