import * as React from 'react'
import {
  Alert,
  Button,
  CodeBlock,
  CodeBlockCode,
  Form,
  FormGroup,
  FormSelect,
  FormSelectOption,
  Flex,
  FlexItem,
  Label,
  Modal,
  ModalVariant,
  TextArea,
  TextInput,
  Title
} from '@patternfly/react-core'
import { UserFileSelect } from '@app/UserFiles/UserFileSelect'
import { useAuth } from '@app/User/AuthProvider'
import * as Constants from '@app/Constants/constants'

type Root = {
  id: number
  work_item_type: string
  work_item_id: number
  work_item_version: number | null
  version_mode: string
  order_index: number
  work_item: any
  available: boolean
  text_load_status?: string
  coverage?: number
  coverage_contribution?: number
}

export const ManageRootsModal: React.FunctionComponent<{
  api: any
  isOpen: boolean
  onClose: () => void
  loadMappingData: (mode: any) => void
  onRootsChanged: () => void
  onAssignSnippet?: (root: Root, snippet: any, type: string) => void
}> = ({ api, isOpen, onClose, loadMappingData, onRootsChanged, onAssignSnippet }) => {
  const auth = useAuth()
  const [assignType, setAssignType] = React.useState('sw-requirement')
  const [search, setSearch] = React.useState('')
  const [candidates, setCandidates] = React.useState<any[]>([])
  const [revisions, setRevisions] = React.useState<any[]>([])
  const [rootHistories, setRootHistories] = React.useState<Record<number, any[]>>({})
  const [userFiles, setUserFiles] = React.useState<any[]>([])
  const [sourceMode, setSourceMode] = React.useState('url')
  const [specificationAnalysis, setSpecificationAnalysis] = React.useState<any>(null)
  const [analysisRoot, setAnalysisRoot] = React.useState<number | null>(null)
  const [rootFilter, setRootFilter] = React.useState('')
  const canWrite = !auth.isGuest() && api?.permissions?.includes('w')
  const [roots, setRoots] = React.useState<Root[]>([])
  const [workItemType, setWorkItemType] = React.useState('document')
  const [workItemId, setWorkItemId] = React.useState('')
  const [workItemVersion, setWorkItemVersion] = React.useState('latest')
  const [orderIndex, setOrderIndex] = React.useState('0')
  const [documentTitle, setDocumentTitle] = React.useState('')
  const [documentUrl, setDocumentUrl] = React.useState('')
  const [rootOrders, setRootOrders] = React.useState<Record<number, string>>({})
  const [rootVersions, setRootVersions] = React.useState<Record<number, string>>({})
  const [message, setMessage] = React.useState('')
  const [isError, setIsError] = React.useState(false)
  const [loading, setLoading] = React.useState(false)
  const rootRefreshGeneration = React.useRef(0)
  const [snippetRoot, setSnippetRoot] = React.useState<Root | null>(null)
  const [snippetSpecification, setSnippetSpecification] = React.useState('')
  const [rootSnippets, setRootSnippets] = React.useState<any[]>([])
  const [snippetSection, setSnippetSection] = React.useState('')
  const [snippetOffset, setSnippetOffset] = React.useState('0')
  const [editingSnippetId, setEditingSnippetId] = React.useState<number | null>(null)

  const authQuery = `user-id=${encodeURIComponent(auth.userId)}&token=${encodeURIComponent(auth.token)}`
  const request = async (path: string, method = 'GET', body?: any) => {
    const response = await fetch(Constants.API_BASE_URL + path, {
      method,
      headers: body ? Constants.JSON_HEADER : undefined,
      body: body ? JSON.stringify({ ...body, 'user-id': auth.userId, token: auth.token }) : undefined
    })
    const payload = await response.json().catch(() => ({}))
    if (!Constants.isHttpSuccessStatus(response.status)) {
      throw new Error(typeof payload === 'string' ? payload : payload?.message || payload?.error || response.statusText)
    }
    return payload
  }

  const refresh = React.useCallback(async () => {
    if (!api?.id || !auth.isLogged()) return
    const generation = ++rootRefreshGeneration.current
    setLoading(true)
    try {
      const data = await request('/mapping/roots?api-id=' + api.id + '&' + authQuery)
      if (generation !== rootRefreshGeneration.current) return
      setRoots(Array.isArray(data) ? data : [])
      setIsError(false)
    } catch (e) {
      if (generation !== rootRefreshGeneration.current) return
      setIsError(true)
      setMessage(String(e))
    } finally {
      if (generation === rootRefreshGeneration.current) setLoading(false)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [api?.id, auth.userId, auth.token])

  React.useEffect(() => {
    if (isOpen) refresh()
  }, [isOpen, refresh])

  React.useEffect(() => {
    if (!isOpen) return
    let cancelled = false
    const timer = setTimeout(async () => {
      try {
        const result = await request(
          '/mapping/roots/work-items?api-id=' +
            api.id +
            '&work-item-type=' +
            workItemType +
            '&search=' +
            encodeURIComponent(search) +
            '&' +
            authQuery
        )
        if (!cancelled) setCandidates(result)
      } catch (error) {
        if (!cancelled) {
          setIsError(true)
          setMessage(String(error))
        }
      }
    }, 250)
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen, search, workItemType, api?.id])

  React.useEffect(() => {
    if (!isOpen) return
    Constants.loadUserFiles(auth, setUserFiles, '', '', true)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen])

  React.useEffect(() => {
    let cancelled = false
    setRevisions([])
    setWorkItemVersion('latest')
    if (workItemId)
      request('/work-items/history?api-id=' + api.id + '&work-item-type=' + workItemType + '&id=' + workItemId + '&' + authQuery)
        .then((data) => {
          if (!cancelled) setRevisions(data)
        })
        .catch((error) => {
          if (!cancelled) {
            setIsError(true)
            setMessage(String(error))
          }
        })
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [workItemId, workItemType])

  React.useEffect(() => {
    let cancelled = false
    Promise.all(
      roots.map(async (root) => [
        root.id,
        await request(
          '/work-items/history?api-id=' + api.id + '&work-item-type=' + root.work_item_type + '&id=' + root.work_item_id + '&' + authQuery
        )
      ])
    )
      .then((entries) => {
        if (!cancelled) setRootHistories(Object.fromEntries(entries))
      })
      .catch((error) => {
        if (!cancelled) {
          setIsError(true)
          setMessage(String(error))
        }
      })
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [roots])

  const openSnippets = async (root: Root) => {
    try {
      const query = '?api-id=' + api.id + '&root-id=' + root.id + '&' + authQuery
      const specification = await request('/mapping/roots/specification' + query)
      const snippets = await request('/mapping/roots/snippets' + query)
      setSnippetRoot(root)
      setSnippetSpecification(specification.raw_specification || '')
      setRootSnippets(Array.isArray(snippets) ? snippets : [])
      setSnippetSection('')
      setSnippetOffset('0')
      setEditingSnippetId(null)
      setMessage('')
    } catch (e) {
      setIsError(true)
      setMessage(String(e))
    }
  }

  const checkRoot = async (root: Root, repair = false) => {
    if (repair && !canWrite) return
    try {
      const query = '?id=' + api.id + '&root-id=' + root.id + '&' + authQuery
      if (repair) await request('/apis/fix-specification-warnings' + query)
      const result = await request('/apis/check-specification' + query)
      setAnalysisRoot(root.id)
      setSpecificationAnalysis(result)
      setIsError(false)
      setMessage(repair ? 'Unambiguous offsets repaired for this root.' : 'Root specification checked.')
      loadMappingData(Constants.force_reload)
      if (snippetRoot?.id === root.id) await openSnippets(root)
    } catch (error) {
      setIsError(true)
      setMessage(String(error))
    }
  }

  const captureSnippetSelection = () => {
    const currentSelection = getSelection()?.toString() || ''
    const anchorParentId = (getSelection()?.anchorNode?.parentNode as any)?.id || ''
    if (currentSelection && anchorParentId === 'traceability-root-snippet-specification') {
      const offset = Constants.getSelectionOffset()
      if (offset >= 0) {
        setSnippetSection(currentSelection)
        setSnippetOffset(String(offset))
      }
    }
  }

  const saveSnippet = async () => {
    if (!canWrite) return
    if (!snippetRoot) return
    const body: any = {
      'api-id': api.id,
      'root-id': snippetRoot.id,
      section: snippetSection,
      offset: Number(snippetOffset)
    }
    if (editingSnippetId !== null) body['snippet-id'] = editingSnippetId
    try {
      await request('/mapping/roots/snippets', editingSnippetId === null ? 'POST' : 'PUT', body)
      setMessage(editingSnippetId === null ? 'Snippet added.' : 'Snippet updated.')
      setIsError(false)
      await openSnippets(snippetRoot)
      loadMappingData(Constants.force_reload)
    } catch (e) {
      setIsError(true)
      setMessage(String(e))
    }
  }

  const editSnippet = (snippet: any) => {
    setEditingSnippetId(snippet.id)
    setSnippetSection(snippet.section)
    setSnippetOffset(String(snippet.offset))
  }

  const deleteSnippet = async (snippet: any) => {
    if (!canWrite) return
    try {
      await request('/mapping/roots/snippets', 'DELETE', {
        'api-id': api.id,
        'snippet-id': snippet.id
      })
      setMessage('Snippet removed.')
      setIsError(false)
      await openSnippets(snippetRoot as Root)
      loadMappingData(Constants.force_reload)
    } catch (e) {
      setIsError(true)
      setMessage(String(e))
    }
  }

  const addRoot = async () => {
    if (!canWrite) return
    setMessage('')
    const payload: any = {
      'api-id': api.id,
      'work-item-type': workItemType,
      'work-item-version': workItemVersion,
      'order-index': Number(orderIndex)
    }
    if (workItemType === 'document' && !workItemId.trim()) {
      payload['work-item'] = {
        title: documentTitle,
        description: 'Traceability root document',
        'document-type': 'file',
        'spdx-relation': '',
        url: documentUrl,
        section: '',
        offset: 0
      }
    } else {
      payload['work-item-id'] = Number(workItemId)
    }
    try {
      await request('/mapping/roots', 'POST', payload)
      setMessage('Traceability root added.')
      setIsError(false)
      setWorkItemId('')
      setDocumentTitle('')
      setDocumentUrl('')
      await refresh()
      onRootsChanged()
      loadMappingData(Constants.force_reload)
    } catch (e) {
      setIsError(true)
      setMessage(String(e))
    }
  }

  const saveRoot = async (root: Root) => {
    if (!canWrite) return
    try {
      await request('/mapping/roots', 'PUT', {
        'api-id': api.id,
        'root-id': root.id,
        'work-item-version': rootVersions[root.id] ?? root.work_item_version ?? 'latest',
        'order-index': Number(rootOrders[root.id] ?? root.order_index)
      })
      setMessage('Root revision setting updated.')
      setIsError(false)
      await refresh()
      onRootsChanged()
      loadMappingData(Constants.force_reload)
    } catch (e) {
      setIsError(true)
      setMessage(String(e))
    }
  }

  const removeRoot = async (root: Root) => {
    if (!canWrite) return
    if (!window.confirm('Remove this traceability root?')) return
    ++rootRefreshGeneration.current
    try {
      await request('/mapping/roots', 'DELETE', { 'api-id': api.id, 'root-id': root.id })
      setRoots((current) => current.filter((item) => item.id !== root.id))
      setMessage('Traceability root removed.')
      setIsError(false)
      await refresh()
      onRootsChanged()
      loadMappingData(Constants.force_reload)
    } catch (e) {
      setIsError(true)
      setMessage(String(e))
      setLoading(false)
    }
  }

  const loadRevisions = async () => {
    try {
      const data = await request(
        '/work-items/history?api-id=' +
          api.id +
          '&work_item_type=' +
          encodeURIComponent(workItemType) +
          '&id=' +
          encodeURIComponent(workItemId) +
          '&' +
          authQuery
      )
      setMessage('Available revisions: ' + (Array.isArray(data) ? data.map((x) => x.version).join(', ') : 'none'))
      setIsError(false)
    } catch (e) {
      setIsError(true)
      setMessage(String(e))
    }
  }

  if (!auth.isLogged()) return null

  return (
    <Modal variant={ModalVariant.large} title='Manage Traceability Roots' isOpen={isOpen} onClose={onClose}>
      <Title headingLevel='h3' size='lg'>
        Add a root work item
      </Title>
      <Form isHorizontal={false}>
        <Flex alignItems={{ default: 'alignItemsFlexEnd' }} flexWrap={{ default: 'wrap' }}>
          <FlexItem>
            <FormGroup label='Work-item type' fieldId='traceability-root-type'>
              <FormSelect
                id='traceability-root-type'
                value={workItemType}
                onChange={(_event, value) => {
                  setWorkItemType(value)
                  setCandidates([])
                  setWorkItemId('')
                  setSearch('')
                }}
              >
                <FormSelectOption value='document' label='Document' />
                <FormSelectOption value='sw-requirement' label='Software requirement' />
                <FormSelectOption value='test-specification' label='Test specification' />
                <FormSelectOption value='test-case' label='Test case' />
                <FormSelectOption value='justification' label='Justification' />
              </FormSelect>
            </FormGroup>
          </FlexItem>
          <FlexItem>
            <FormGroup label='Existing work-item ID' fieldId='traceability-root-id'>
              <TextInput
                id='traceability-root-search'
                aria-label='Search existing work items'
                value={search}
                onChange={(_event, value) => setSearch(value)}
                placeholder='Search by title or ID'
              />
              <FormSelect id='traceability-root-id' value={workItemId} onChange={(_event, value) => setWorkItemId(value)}>
                <FormSelectOption value='' label={workItemType === 'document' ? 'Create a new document' : 'Select an existing item'} />
                {candidates.map((item) => (
                  <FormSelectOption key={item.id} value={String(item.id)} label={'#' + item.id + ' · ' + item.title} />
                ))}
              </FormSelect>
            </FormGroup>
          </FlexItem>
          <FlexItem>
            <FormGroup label='Revision (latest or number)' fieldId='traceability-root-version'>
              <FormSelect id='traceability-root-version' value={workItemVersion} onChange={(_event, value) => setWorkItemVersion(value)}>
                <FormSelectOption value='latest' label='Latest revision' />
                {revisions.map((revision) => (
                  <FormSelectOption
                    key={revision.version}
                    value={String(revision.version)}
                    label={'Revision ' + revision.version + ' · ' + (revision.updated_at || '')}
                  />
                ))}
              </FormSelect>
            </FormGroup>
          </FlexItem>
          <FlexItem>
            <FormGroup label='Order' fieldId='traceability-root-order'>
              <TextInput id='traceability-root-order' value={orderIndex} onChange={(_event, value) => setOrderIndex(value)} />
            </FormGroup>
          </FlexItem>
          <FlexItem>
            <Button variant='secondary' onClick={loadRevisions} isDisabled={!workItemId.trim()}>
              List revisions
            </Button>
          </FlexItem>
          <FlexItem>
            <Button
              onClick={addRoot}
              isDisabled={!canWrite || (!workItemId.trim() && !(workItemType === 'document' && documentTitle.trim() && documentUrl.trim()))}
            >
              Add root
            </Button>
          </FlexItem>
        </Flex>
        {workItemType === 'document' && !workItemId.trim() && (
          <Flex>
            <FlexItem flex={{ default: 'flex_1' }}>
              <FormGroup label='New document title' fieldId='traceability-document-title'>
                <TextInput id='traceability-document-title' value={documentTitle} onChange={(_event, value) => setDocumentTitle(value)} />
              </FormGroup>
            </FlexItem>
            <FlexItem flex={{ default: 'flex_2' }}>
              <FormGroup label='Document URL or uploaded-file path' fieldId='traceability-document-url'>
                <FormSelect
                  aria-label='Document source'
                  value={sourceMode}
                  onChange={(_event, value) => {
                    setSourceMode(value)
                    setDocumentUrl('')
                  }}
                >
                  <FormSelectOption value='url' label='URL' />
                  <FormSelectOption value='file' label='Uploaded file' />
                </FormSelect>
                {sourceMode === 'file' ? (
                  <UserFileSelect
                    id='traceability-document-file'
                    userFiles={userFiles}
                    value={documentUrl}
                    onChange={(_event, value) => setDocumentUrl(value)}
                  />
                ) : (
                  <TextInput id='traceability-document-url' value={documentUrl} onChange={(_event, value) => setDocumentUrl(value)} />
                )}
              </FormGroup>
            </FlexItem>
          </Flex>
        )}
      </Form>
      {message && <Alert isInline variant={isError ? 'danger' : 'success'} title={message} />}
      <Title headingLevel='h3' size='lg'>
        Configured roots
      </Title>
      {loading && <p>Loading roots…</p>}
      {!loading && roots.length === 0 && <p>No traceability roots have been configured.</p>}
      <TextInput aria-label='Filter configured roots' value={rootFilter} onChange={(_event, value) => setRootFilter(value)} />
      {roots
        .filter((root) => JSON.stringify(root).toLowerCase().includes(rootFilter.toLowerCase()))
        .map((root) => (
          <div key={root.id} className='pf-v5-u-py-md pf-v5-u-border-bottom'>
            <Flex alignItems={{ default: 'alignItemsCenter' }}>
              <FlexItem flex={{ default: 'flex_1' }}>
                <strong>
                  #{root.id} · {root.work_item_type} #{root.work_item_id}
                </strong>
                <p>
                  {root.available
                    ? root.work_item?.title || root.work_item?.description || ''
                    : 'Referenced work item or revision is unavailable.'}
                </p>
                <p>
                  Source: {root.text_load_status} · Coverage: {root.coverage ?? 0}% · Weight: {root.coverage_contribution ?? 0}%
                </p>
                <small>
                  Current selection: {root.version_mode === 'latest' ? 'Latest revision' : 'Pinned revision ' + root.work_item_version}
                </small>
              </FlexItem>
              <FlexItem>
                <FormSelect
                  aria-label={'Revision for root ' + root.id}
                  value={rootVersions[root.id] ?? root.work_item_version ?? 'latest'}
                  onChange={(_event, value) => setRootVersions((prev) => ({ ...prev, [root.id]: value }))}
                >
                  <FormSelectOption value='latest' label='Latest revision' />
                  {(rootHistories[root.id] || []).map((revision) => (
                    <FormSelectOption key={revision.version} value={String(revision.version)} label={'Revision ' + revision.version} />
                  ))}
                </FormSelect>
              </FlexItem>
              <FlexItem>
                <TextInput
                  aria-label={'Order for root ' + root.id}
                  value={rootOrders[root.id] ?? String(root.order_index)}
                  onChange={(_event, value) => setRootOrders((previous) => ({ ...previous, [root.id]: value }))}
                />
                <Button
                  size='sm'
                  variant='secondary'
                  isDisabled={!canWrite || !/^\d+$/.test(rootOrders[root.id] ?? String(root.order_index))}
                  onClick={() => saveRoot(root)}
                >
                  Save revision
                </Button>
              </FlexItem>
              {root.work_item_type === 'document' && (
                <FlexItem>
                  <Button size='sm' variant='secondary' onClick={() => openSnippets(root)}>
                    Manage snippets
                  </Button>
                  <Button size='sm' variant='link' onClick={() => checkRoot(root)}>
                    Check source
                  </Button>
                  <Button size='sm' variant='link' isDisabled={!canWrite} onClick={() => checkRoot(root, true)}>
                    Repair offsets
                  </Button>
                </FlexItem>
              )}
              <FlexItem>
                <Button size='sm' variant='danger' isDisabled={!canWrite} onClick={() => removeRoot(root)}>
                  Remove
                </Button>
              </FlexItem>
            </Flex>
          </div>
        ))}
      {specificationAnalysis && (
        <div aria-label='Root specification analysis'>
          <h3>Source analysis · root #{analysisRoot}</h3>
          {Object.entries(specificationAnalysis).map(([type, result]: [string, any]) => (
            <div key={type}>
              <strong>{type}</strong>: {result.ok?.length || 0} current, {result.warning?.length || 0} repairable, {result.ko?.length || 0}{' '}
              unresolved
              {(result.warning || []).map((item) => (
                <p key={item.id}>
                  {item.title}: offset {item['old-offset']} → {item['new-offset']}
                </p>
              ))}
              {(result.ko || []).map((item) => (
                <p key={item.id}>{item.title}: text missing or ambiguous; review required</p>
              ))}
            </div>
          ))}
        </div>
      )}
      {snippetRoot && (
        <div className='pf-v5-u-mt-lg'>
          <Title headingLevel='h3' size='lg'>
            Document snippets · root #{snippetRoot.id}
          </Title>
          <p>Select text below to define a persistent section boundary.</p>
          <CodeBlock className='code-fixed-height'>
            <CodeBlockCode>
              <div id='traceability-root-snippet-specification' data-offset={snippetOffset} onMouseUp={captureSnippetSelection}>
                {snippetSpecification}
              </div>
            </CodeBlockCode>
          </CodeBlock>
          <Form>
            <FormGroup label='Snippet text' fieldId='traceability-root-snippet-text'>
              <TextArea id='traceability-root-snippet-text' value={snippetSection} onChange={(_event, value) => setSnippetSection(value)} />
            </FormGroup>
            <FormGroup label='Offset' fieldId='traceability-root-snippet-offset'>
              <TextInput
                id='traceability-root-snippet-offset'
                value={snippetOffset}
                onChange={(_event, value) => setSnippetOffset(value)}
              />
            </FormGroup>
            <Flex>
              <FlexItem>
                <Button onClick={saveSnippet} isDisabled={!canWrite || !snippetSection.trim() || !/^\d+$/.test(snippetOffset)}>
                  {editingSnippetId === null ? 'Add snippet' : 'Save snippet'}
                </Button>
              </FlexItem>
              <FlexItem>
                <Button
                  variant='link'
                  onClick={() => {
                    setEditingSnippetId(null)
                    setSnippetSection('')
                    setSnippetOffset('0')
                  }}
                >
                  Clear
                </Button>
              </FlexItem>
              <FlexItem>
                <Button variant='link' onClick={() => setSnippetRoot(null)}>
                  Close snippets
                </Button>
              </FlexItem>
            </Flex>
          </Form>
          {rootSnippets.map((snippet: any) => (
            <Flex key={snippet.id} alignItems={{ default: 'alignItemsCenter' }}>
              <FlexItem flex={{ default: 'flex_1' }}>
                <p>
                  #{snippet.id} · offset {snippet.offset} · revision {snippet.version}
                </p>
                <p>{snippet.section}</p>
                {snippet.match ? <Label color='green'>Current</Label> : <Label color='red'>Stale document text</Label>}
              </FlexItem>
              {onAssignSnippet && (
                <FlexItem>
                  <FormSelect
                    aria-label='Work-item type for snippet assignment'
                    value={assignType}
                    onChange={(_event, value) => setAssignType(value)}
                  >
                    {['sw-requirement', 'test-specification', 'test-case', 'document', 'justification'].map((type) => (
                      <FormSelectOption key={type} value={type} label={type} />
                    ))}
                  </FormSelect>
                  <Button
                    size='sm'
                    isDisabled={!canWrite || !snippet.match}
                    onClick={() => onAssignSnippet(snippetRoot, snippet, assignType)}
                  >
                    Assign work item to snippet
                  </Button>
                </FlexItem>
              )}
              <FlexItem>
                <Button size='sm' variant='secondary' onClick={() => editSnippet(snippet)}>
                  Edit
                </Button>
              </FlexItem>
              <FlexItem>
                <Button size='sm' variant='danger' isDisabled={!canWrite} onClick={() => deleteSnippet(snippet)}>
                  Delete
                </Button>
              </FlexItem>
            </Flex>
          ))}
        </div>
      )}
      <Flex justifyContent={{ default: 'justifyContentFlexEnd' }}>
        <FlexItem>
          <Button variant='primary' onClick={onClose}>
            Close
          </Button>
        </FlexItem>
      </Flex>
    </Modal>
  )
}
