import { useState } from 'react'
import { Alert, Button, Form } from 'react-bootstrap'
import { Controller, useForm, useWatch } from 'react-hook-form'
import { getGuidanceOptions } from '../api/student'
import { PROBLEM_LIMITS as L } from '../constants/student'
import useFetch from '../hooks/useFetch'
import { showApiErrors } from '../utils/apiErrors'
import { required } from '../utils/rules'
import Field from './Field'
import Loading from './Loading'
import ProblemCoach from './ProblemCoach'
import TagPicker from './TagPicker'
import ProgressButton from './ProgressButton'

const EMPTY = { problem: '', tags: [], goal: '', guidance: [] }
// The API's field names, and the form fields they belong to.
const API_FIELDS = { description: 'problem', tags: 'tags', desired_outcome: 'goal', guidance_preferences: 'guidance' }

// US-20: zero or more guidance preferences from a fixed list. A saved choice that is no longer in
// the list stays visible, so editing a problem never drops it silently.
function GuidancePicker({ value, onChange }) {
  const [options] = useFetch(getGuidanceOptions)
  if (!options) return <Loading variant="lines" />
  const all = [...options, ...value.filter((v) => !options.includes(v))]
  const toggle = (name) => onChange(value.includes(name) ? value.filter((v) => v !== name) : [...value, name])
  return all.map((name) => (
    <Form.Check key={name} id={`guidance-${name}`} label={name} checked={value.includes(name)} onChange={() => toggle(name)} />
  ))
}

// The problem form, for submitting a new problem and for editing one. coach shows the AI problem coach (S2).
export default function ProblemForm({ defaultValues = EMPTY, submitLabel, onSubmit, onCancel, coach = false }) {
  const {
    register,
    handleSubmit,
    control,
    setValue,
    setError,
    formState: { errors, isSubmitting },
  } = useForm({ defaultValues })
  const [formError, setFormError] = useState('')
  // A refusal from the API is shown on the form: field errors under their fields, anything else
  // (such as "You already have an open problem.") above them.
  const submit = async (values) => {
    setFormError('')
    try {
      await onSubmit(values)
    } catch (error) {
      setFormError(showApiErrors(error, setError, API_FIELDS))
    }
  }
  const problem = useWatch({ control, name: 'problem' })
  const tags = useWatch({ control, name: 'tags' })
  const length = problem.length
  // Suggested tags join the chosen ones, up to the limit.
  const addTags = (names) =>
    setValue('tags', [...tags, ...names.filter((n) => !tags.includes(n))].slice(0, L.tagsMax), { shouldValidate: true })
  return (
    <Form onSubmit={handleSubmit(submit)} noValidate>
      {formError && <Alert variant="danger">{formError}</Alert>}
      <Field
        label="Describe your problem"
        as="textarea"
        rows={5}
        error={errors.problem}
        {...register('problem', {
          ...required('Describe your problem.', L.descMax),
          minLength: { value: L.descMin, message: `Write at least ${L.descMin} characters so IIC can understand it.` },
        })}
      />
      <div className="form-text text-end mb-3">
        {length} / {L.descMax}
      </div>
      {coach && <ProblemCoach text={problem} selected={tags} onAdd={addTags} />}

      <div className="mb-3">
        <div className="form-label">Topics</div>
        <Controller
          name="tags"
          control={control}
          rules={{ validate: (v) => (v.length >= 1 && v.length <= L.tagsMax) || `Choose 1 to ${L.tagsMax} topics.` }}
          render={({ field, fieldState }) => (
            <TagPicker value={field.value} onChange={field.onChange} max={L.tagsMax} error={fieldState.error} />
          )}
        />
      </div>

      <Field
        label="What do you want to achieve?"
        as="textarea"
        rows={2}
        error={errors.goal}
        {...register('goal', required('Say what you want to achieve.', L.goalMax))}
      />

      <div className="mb-3">
        <div className="form-label">How do you like to be guided? (optional)</div>
        <Controller
          name="guidance"
          control={control}
          render={({ field }) => <GuidancePicker value={field.value ?? []} onChange={field.onChange} />}
        />
        <Form.Text className="d-block">Choose any that fit. Only IIC sees this, next to each mentor’s style.</Form.Text>
        {errors.guidance && <div className="text-danger small">{errors.guidance.message}</div>}
      </div>

      <div className="d-flex gap-2 justify-content-end">
        {onCancel && (
          <Button variant="light" onClick={onCancel}>
            Cancel
          </Button>
        )}
        <ProgressButton type="submit" busy={isSubmitting} ok={!formError} busyLabel="Saving…">
          {submitLabel}
        </ProgressButton>
      </div>
    </Form>
  )
}
