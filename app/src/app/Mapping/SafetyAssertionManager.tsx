import * as React from 'react'
import {
  Alert,
  Button,
  Form,
  FormGroup,
  FormSelect,
  FormSelectOption,
  Modal,
  ModalVariant,
  TextArea,
  TextInput,
  Title,
  Flex,
  FlexItem,
  Label
} from '@patternfly/react-core'
import { useAuth } from '@app/User/AuthProvider'
import * as Constants from '@app/Constants/constants'

type Assertion = {
  id: number
  classification: string
  rationale: string
  version: number
  used: boolean
}

export const SafetyAssertionManager: React.FunctionComponent<{
  isOpen: boolean
  onClose: () => void
}> = ({ isOpen, onClose }) => {
  const auth = useAuth()
  const [items, setItems] = React.useState<Assertion[]>([])
  const [usage, setUsage] = React.useState<Record<number, any[]>>({})
  const [history, setHistory] = React.useState<Record<number, any[]>>({})
  const [classification, setClassification] = React.useState('QM')
  const [rationale, setRationale] = React.useState('')
  const [editingId, setEditingId] = React.useState<number | null>(null)
  const [message, setMessage] = React.useState('')
  const [error, setError] = React.useState(false)
  const [workType, setWorkType] = React.useState('sw-requirement')
  const [workId, setWorkId] = React.useState('')
  const [workVersion, setWorkVersion] = React.useState('1')

  const authQuery = `user-id=${encodeURIComponent(auth.userId)}&token=${encodeURIComponent(auth.token)}`
  const request = async (url: string, method = 'GET', body?: object) => {
    const response = await fetch(Constants.API_BASE_URL + url + (url.includes('?') ? '&' : '?') + authQuery, {
      method,
      headers: body ? Constants.JSON_HEADER : undefined,
      body: body ? JSON.stringify(Object.assign({}, body, { 'user-id': auth.userId, token: auth.token })) : undefined
    })
    const payload = await response.json().catch(() => ({}))
    if (!Constants.isHttpSuccessStatus(response.status)) {
      throw new Error(payload.message || payload.error || response.statusText)
    }
    return payload
  }

  const refresh = React.useCallback(async () => {
    try {
      const data = await request('/safety-assertions')
      const assertions = Array.isArray(data) ? data : []
      setItems(assertions)
      const associations = await Promise.all(
        assertions.map(async (item: Assertion) => {
          try {
            return [item.id, await request('/safety-assertions/' + item.id + '/work-items')] as const
          } catch {
            return [item.id, []] as const
          }
        })
      )
      setUsage(Object.fromEntries(associations))
    } catch (e) {
      setError(true)
      setMessage(String(e))
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [auth.userId, auth.token])

  React.useEffect(() => {
    if (isOpen && auth.isLogged()) refresh()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen])

  const reset = () => {
    setEditingId(null)
    setClassification('QM')
    setRationale('')
  }

  const save = async () => {
    try {
      const payload = { classification, rationale, ...(editingId ? { id: editingId } : {}) }
      await request('/safety-assertions', editingId ? 'PUT' : 'POST', payload)
      setMessage(editingId ? 'Assertion revision saved.' : 'Assertion created.')
      setError(false)
      reset()
      await refresh()
    } catch (e) {
      setError(true)
      setMessage(String(e))
    }
  }

  const edit = (item: Assertion) => {
    setEditingId(item.id)
    setClassification(item.classification)
    setRationale(item.rationale)
  }

  const remove = async (id: number) => {
    try {
      await request('/safety-assertions', 'DELETE', { id })
      setMessage('Assertion deleted.')
      setError(false)
      await refresh()
    } catch (e) {
      setError(true)
      setMessage(String(e))
    }
  }

  const unlink = async (assertionId: number, linkId: number) => {
    try {
      await request('/safety-assertions/' + assertionId + '/work-items', 'DELETE', { id: linkId })
      setMessage('Association removed.')
      setError(false)
      await refresh()
    } catch (e) {
      setError(true)
      setMessage(String(e))
    }
  }

  const loadHistory = async (item: Assertion) => {
    try {
      const rows = await request('/safety-assertions/' + item.id + '/history')
      setHistory((prev) => ({ ...prev, [item.id]: Array.isArray(rows) ? rows : [] }))
    } catch (e) {
      setError(true)
      setMessage(String(e))
    }
  }

  const link = async (item: Assertion) => {
    try {
      await request(`/safety-assertions/${item.id}/work-items`, 'POST', {
        work_item_type: workType,
        work_item_id: Number(workId),
        work_item_version: workVersion,
        safety_assertion_version: item.version
      })
      setMessage(`Assertion #${item.id} linked to the selected work-item revision.`)
      setError(false)
      setWorkId('')
      await refresh()
    } catch (e) {
      setError(true)
      setMessage(String(e))
    }
  }

  if (!auth.isLogged()) return null
  return (
    <Modal variant={ModalVariant.large} title='Safety Assertions' isOpen={isOpen} onClose={onClose}>
      <Title headingLevel='h3' size='lg'>
        Create or revise an assertion
      </Title>
      <Form>
        <FormGroup label='Classification' fieldId='safety-assertion-classification'>
          <TextInput id='safety-assertion-classification' value={classification} onChange={(_event, value) => setClassification(value)} />
        </FormGroup>
        <FormGroup label='Rationale / assertion statement' fieldId='safety-assertion-rationale'>
          <TextArea id='safety-assertion-rationale' value={rationale} rows={3} onChange={(_event, value) => setRationale(value)} />
        </FormGroup>
        <Flex>
          <FlexItem>
            <Button onClick={save} isDisabled={!classification.trim() || !rationale.trim()}>
              {editingId ? 'Save new revision' : 'Create assertion'}
            </Button>
          </FlexItem>
          {editingId !== null && (
            <FlexItem>
              <Button variant='link' onClick={reset}>
                Cancel edit
              </Button>
            </FlexItem>
          )}
        </Flex>
      </Form>
      {message && <Alert isInline variant={error ? 'danger' : 'success'} title={message} />}
      <Title headingLevel='h3' size='lg'>
        Existing assertions
      </Title>
      {items.map((item) => (
        <div key={item.id} className='pf-v5-u-py-md pf-v5-u-border-bottom'>
          <Flex alignItems={{ default: 'alignItemsCenter' }}>
            <FlexItem flex={{ default: 'flex_1' }}>
              <strong>
                #{item.id} · {item.classification}
              </strong>{' '}
              <Label color='blue'>v{item.version}</Label>
              <p>{item.rationale}</p>
              <small>{(usage[item.id] || []).length} linked work-item revision(s)</small>
              {(usage[item.id] || []).map((link: any) => (
                <p key={link.id} className='pf-v5-u-font-size-sm'>
                  Used by {link.work_item_type} #{link.work_item_id} · work-item v{link.work_item_version} · assertion v
                  {link.safety_assertion_version}
                  <Button variant='link' size='sm' onClick={() => unlink(item.id, link.id)}>
                    Remove association
                  </Button>
                </p>
              ))}
              {(history[item.id] || []).map((revision: any) => (
                <p key={revision.version} className='pf-v5-u-font-size-sm'>
                  Revision {revision.version} · {revision.classification} · {revision.created_by} · {revision.created_at}
                  <br />
                  {revision.rationale}
                </p>
              ))}
            </FlexItem>
            <FlexItem>
              <Button variant='secondary' size='sm' onClick={() => edit(item)}>
                Revise
              </Button>
            </FlexItem>
            <FlexItem>
              <Button variant='link' size='sm' onClick={() => loadHistory(item)}>
                History
              </Button>
            </FlexItem>
            <FlexItem>
              <Button variant='danger' size='sm' isDisabled={item.used} onClick={() => remove(item.id)}>
                Delete
              </Button>
            </FlexItem>
          </Flex>
          <Form>
            <Flex>
              <FlexItem>
                <FormGroup label='Work item type' fieldId={`assertion-work-type-${item.id}`}>
                  <FormSelect id={`assertion-work-type-${item.id}`} value={workType} onChange={(_e, v) => setWorkType(v)}>
                    <FormSelectOption value='sw-requirement' label='Software requirement' />
                    <FormSelectOption value='test-specification' label='Test specification' />
                    <FormSelectOption value='test-case' label='Test case' />
                    <FormSelectOption value='justification' label='Justification' />
                    <FormSelectOption value='document' label='Document' />
                    <FormSelectOption value='api' label='API' />
                  </FormSelect>
                </FormGroup>
              </FlexItem>
              <FlexItem>
                <FormGroup label='Work item ID' fieldId={`assertion-work-id-${item.id}`}>
                  <TextInput id={`assertion-work-id-${item.id}`} value={workId} onChange={(_e, v) => setWorkId(v)} />
                </FormGroup>
              </FlexItem>
              <FlexItem>
                <FormGroup label='Work item version' fieldId={`assertion-work-version-${item.id}`}>
                  <TextInput id={`assertion-work-version-${item.id}`} value={workVersion} onChange={(_e, v) => setWorkVersion(v)} />
                </FormGroup>
              </FlexItem>
              <FlexItem>
                <Button size='sm' variant='primary' isDisabled={!workId.trim() || !/^\d+$/.test(workId)} onClick={() => link(item)}>
                  Associate
                </Button>
              </FlexItem>
            </Flex>
          </Form>
        </div>
      ))}
    </Modal>
  )
}
