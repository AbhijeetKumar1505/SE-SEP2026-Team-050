import { useState } from 'react'
import { Alert, Button, Form, ListGroup } from 'react-bootstrap'
import { useForm } from 'react-hook-form'
import Field from '../../../components/Field'
import Section from '../../../components/Section'
import { plural } from '../../../utils/format'
import { required } from '../../../utils/rules'
import ProgressButton from '../../../components/ProgressButton'

// US-01: the domains students can sign up with. The API lists each as { domain, users }, where users is
// how many accounts are on it. Removing one stops new sign-ups only; the API keeps at least one (409).
export default function DomainList({ domains, onAdd, onRemove }) {
  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors, isSubmitting, isSubmitSuccessful },
  } = useForm()
  const [removeError, setRemoveError] = useState('')
  const add = async ({ domain }) => {
    try {
      await onAdd(domain.trim().toLowerCase())
    } catch (e) {
      setError('domain', { type: 'server', message: e.message }) // such as "… is already approved."
      return
    }
    reset()
  }
  const remove = (domain) => {
    setRemoveError('')
    return onRemove(domain).catch((e) => setRemoveError(e.message))
  }
  return (
    <Section title="Approved email domains">
      <p className="small text-muted">
        Students can sign up only with an email on these domains. Removing one stops new sign-ups from it; accounts already on it keep
        working.
      </p>
      {removeError && (
        <Alert variant="danger" dismissible onClose={() => setRemoveError('')}>
          {removeError}
        </Alert>
      )}
      <ListGroup className="mb-3">
        {domains.map(({ domain, users }) => (
          <ListGroup.Item key={domain} className="d-flex justify-content-between align-items-center gap-3">
            <span>
              {domain}
              <span className="small text-muted ms-2">{plural(users ?? 0, 'account')}</span>
            </span>
            <Button variant="link" className="text-danger p-0" aria-label={`Remove ${domain}`} onClick={() => remove(domain)}>
              <i className="bi bi-x-lg" />
            </Button>
          </ListGroup.Item>
        ))}
      </ListGroup>
      <Form onSubmit={handleSubmit(add)} noValidate>
        <Field
          label="Add a domain"
          placeholder="e.g. ds.study.iitm.ac.in"
          error={errors.domain}
          {...register('domain', {
            ...required('Enter a domain.', 100),
            pattern: { value: /^[a-z0-9-]+(\.[a-z0-9-]+)+$/i, message: 'Enter a valid domain, like ds.study.iitm.ac.in.' },
          })}
        />
        <ProgressButton type="submit" variant="outline-primary" busy={isSubmitting} ok={isSubmitSuccessful} doneLabel="Added">
          Add domain
        </ProgressButton>
      </Form>
    </Section>
  )
}
