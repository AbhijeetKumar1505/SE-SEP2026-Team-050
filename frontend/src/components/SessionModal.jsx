import { useState } from 'react'
import { Alert } from 'react-bootstrap'
import { useForm, useWatch } from 'react-hook-form'
import Field from './Field'
import FormModal from './FormModal'
import { CHANNELS } from '../constants/mentor'
import { showApiErrors } from '../utils/apiErrors'
import { nowTime, today } from '../utils/format'
import { LINK, optional } from '../utils/rules'

const DEFAULTS = { channel: CHANNELS[0] }
// The API's rules (US-11): a planned session is in the future, a held one is not, and lasts 5 to 240 minutes.
const MIN_MINUTES = 5
const MAX_MINUTES = 240
// The API's field names, and the form fields they belong to.
const API_FIELDS = {
  date: 'date',
  time: 'time',
  scheduled_at: 'date',
  duration: 'duration',
  channel: 'channel',
  link: 'link',
  topic: 'topic',
}

// The fields live in their own component so they register only while the dialog is open.
function SessionFields({ planned, session, form: { register, errors, control, getValues } }) {
  const channel = useWatch({ control, name: 'channel', defaultValue: session?.channel ?? DEFAULTS.channel })
  const dateRule = (d) => (planned ? d >= today() || 'Pick today or a later date.' : d <= today() || 'Pick today or an earlier date.')
  const timeRule = (t) => getValues('date') !== today() || t > nowTime() || 'Pick a time later than now.'
  return (
    <>
      <Field label="Date" type="date" error={errors.date} {...register('date', { required: 'Choose a date.', validate: dateRule })} />
      {planned ? (
        <Field
          label="Time"
          type="time"
          error={errors.time}
          {...register('time', { required: 'Choose a time.', validate: timeRule, deps: ['date'] })}
        />
      ) : (
        <Field
          label="Duration (minutes)"
          type="number"
          error={errors.duration}
          {...register('duration', {
            required: 'Enter how long it lasted.',
            valueAsNumber: true,
            min: { value: MIN_MINUTES, message: `At least ${MIN_MINUTES} minutes.` },
            max: { value: MAX_MINUTES, message: `At most ${MAX_MINUTES} minutes.` },
            validate: (v) => Number.isInteger(v) || 'Enter a whole number.',
          })}
        />
      )}
      <Field label="Channel" options={CHANNELS} {...register('channel')} />
      {planned && channel === 'Google Meet' && (
        <Field
          label="Meeting link (optional)"
          type="url"
          placeholder="https://"
          error={errors.link}
          {...register('link', { ...optional(300), pattern: LINK })}
        />
      )}
      {!planned && (
        <Field
          label="Topic (optional)"
          placeholder="e.g. Learning plan and skills"
          error={errors.topic}
          {...register('topic', optional(100))}
        />
      )}
    </>
  )
}

// One dialog for scheduling (kind "planned") and logging (kind "held"), new or existing sessions.
// If the API refuses, the dialog stays open: field errors go under their fields, anything else
// (such as "Only an active mentorship can log or schedule sessions.") above them.
export default function SessionModal({ show, title, submitLabel, kind, session, onClose, onSave }) {
  const planned = kind === 'planned'
  const form = useForm({
    shouldUnregister: true, // fields of the other kind are dropped
    values: session ?? DEFAULTS,
  })
  const [formError, setFormError] = useState('')
  const submit = async (values) => {
    setFormError('')
    try {
      await onSave({ ...values, status: planned ? 'Planned' : 'Held' })
    } catch (error) {
      setFormError(showApiErrors(error, form.setError, API_FIELDS))
      return
    }
    onClose()
  }
  return (
    <FormModal
      show={show}
      title={title}
      submitLabel={submitLabel}
      busy={form.formState.isSubmitting}
      onClose={onClose}
      onExited={() => {
        form.reset()
        setFormError('')
      }}
      onSubmit={form.handleSubmit(submit)}
    >
      {formError && <Alert variant="danger">{formError}</Alert>}
      <SessionFields
        planned={planned}
        session={session}
        form={{ register: form.register, errors: form.formState.errors, control: form.control, getValues: form.getValues }}
      />
    </FormModal>
  )
}
