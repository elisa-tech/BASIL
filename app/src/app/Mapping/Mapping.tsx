import * as React from 'react'
import * as Constants from '../Constants/constants'
import { Flex, FlexItem, PageGroup, PageSection, PageSectionVariants } from '@patternfly/react-core'
import { MappingBreadCrumb } from './MappingBreadCrumb'
import { MappingPageSection } from './MappingPageSection'
import { useParams } from 'react-router-dom'
import { useAuth } from '../User/AuthProvider'
import { AlertBanner } from '@app/Common/Alert/AlertBanner'
import { ModalNotification } from '@app/Common/Modal/ModalNotification'

const Mapping: React.FunctionComponent = () => {
  const auth = useAuth()
  const [mappingViewSelectValue, setMappingViewSelectValue] = React.useState('')
  const [mappingViewSelectValueOld, setMappingViewSelectValueOld] = React.useState('')
  const [num, setNum] = React.useState(0)
  const mappingRequestGeneration = React.useRef(0)
  const rootsRequestGeneration = React.useRef(0)
  const [apiData, setApiData] = React.useState(null)
  const [mappingData, setMappingData] = React.useState<any[]>([])
  const [unmappingData, setUnmappingData] = React.useState<any[]>([])
  const [dynamicViewData, setDynamicViewData] = React.useState(null)
  const [traceabilityRoots, setTraceabilityRoots] = React.useState<any[]>([])
  const [selectedRootId, setSelectedRootId] = React.useState<string>('')
  const [safetyAssertionWorkItems, setSafetyAssertionWorkItems] = React.useState<any[]>([])
  const [totalCoverage, setTotalCoverage] = React.useState(-1)
  const { api_id } = useParams<{ api_id: string }>()

  const [modalNotificationShowState, setModalNotificationShowState] = React.useState(false)
  const [modalNotificationTitle, setModalNotificationTitle] = React.useState('')
  const [modalNotificationMessage, setModalNotificationMessage] = React.useState('')

  //view
  //const search = window.location.search
  //const params = new URLSearchParams(search)
  //const queryView = params.get('view')

  const loadMappingData = (force_reload) => {
    if (!Constants.isValidId(api_id)) {
      return
    }

    if (force_reload == false || force_reload == undefined) {
      if (num > 0) {
        return
      }
    }
    const generation = ++mappingRequestGeneration.current
    let url = Constants.API_BASE_URL + '/mapping/root/dynamic-view'
    url += '?api-id=' + api_id
    if (selectedRootId) url += '&root-id=' + selectedRootId

    let rootUrl = Constants.API_BASE_URL + '/mapping/root/specifications?api-id=' + api_id
    rootUrl += '&mapping-view=' + encodeURIComponent(mappingViewSelectValue)
    if (auth.isLogged()) {
      url += '&user-id=' + auth.userId + '&token=' + auth.token
      rootUrl += '&user-id=' + auth.userId + '&token=' + auth.token
    }

    setNum(num + 1)

    let usageUrl = Constants.API_BASE_URL + '/safety-assertions/usage?api-id=' + api_id
    if (auth.isLogged()) {
      usageUrl += '&user-id=' + auth.userId + '&token=' + auth.token
    }
    fetch(usageUrl)
      .then((res) => res.json())
      .then((data) => {
        if (generation === mappingRequestGeneration.current) setSafetyAssertionWorkItems(Array.isArray(data) ? data : [])
      })
      .catch((err) => console.log(err.message))

    if (mappingViewSelectValue === Constants._DV) {
      fetch(url)
        .then((res) => res.json())
        .then((data) => {
          if (generation !== mappingRequestGeneration.current) return
          setDynamicViewData(data)
          setMappingData([])
          setUnmappingData([])
          setTotalCoverage(data.total_coverage ?? 0)
          updateLastCoverage(data.total_coverage ?? 0)
        })
        .catch((err) => console.log(err.message))
      return
    }

    fetch(rootUrl)
      .then((res) => res.json())
      .then((data) => {
        if (generation !== mappingRequestGeneration.current) return
        const sections = selectedRootId ? data.sections?.[selectedRootId] || [] : Object.values(data.sections || {}).flat()
        const unmapped = selectedRootId ? data.unmapped?.[selectedRootId] || [] : Object.values(data.unmapped || {}).flat()
        setDynamicViewData(null)
        setMappingData(sections)
        setUnmappingData(unmapped)
        setTotalCoverage(data.total_coverage ?? 0)
        updateLastCoverage(data.total_coverage ?? 0)
      })
      .catch((err) => {
        console.log(err.message)
      })
  }

  const refreshRoots = () => {
    if (!Constants.isValidId(api_id)) return
    const generation = ++rootsRequestGeneration.current
    let url = Constants.API_BASE_URL + '/mapping/roots?api-id=' + api_id
    if (auth.isLogged()) {
      url += '&user-id=' + auth.userId + '&token=' + auth.token
    }
    fetch(url)
      .then((res) => res.json())
      .then((data) => {
        if (generation !== rootsRequestGeneration.current) return
        const nextRoots = Array.isArray(data) ? data : []
        setTraceabilityRoots(nextRoots)
        if (!nextRoots.some((root) => String(root.id) === selectedRootId)) {
          setSelectedRootId(nextRoots.length ? String(nextRoots[0].id) : '')
        }
      })
      .catch((err) => console.log(err.message))
  }

  React.useEffect(() => {
    refreshRoots()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [api_id])

  React.useEffect(() => {
    const loadApiData = () => {
      let url = Constants.API_BASE_URL + Constants.API_API_SPECIFICATIONS_ENDPOINT + '?api-id=' + api_id

      if (auth.isLogged()) {
        url += '&user-id=' + auth.userId + '&token=' + auth.token
      }

      fetch(url)
        .then((res) => res.json())
        .then((data) => {
          setApiData(data)
          setMappingViewSelectValueOld(mappingViewSelectValue)
          if (data.default_view != '' && data.default_view != 'null' && data.default_view != undefined) {
            setMappingViewSelectValue(data.default_view)
          } else {
            setMappingViewSelectValue(Constants.DEFAULT_VIEW)
          }
        })
        .catch((err) => {
          console.log(err.message)
        })
    }

    loadApiData()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  React.useEffect(() => {
    if (mappingViewSelectValue != mappingViewSelectValueOld) {
      loadMappingData(Constants.force_reload)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mappingViewSelectValue])

  React.useEffect(() => {
    if (mappingViewSelectValue) {
      loadMappingData(Constants.force_reload)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedRootId])

  React.useEffect(() => {
    if (traceabilityRoots.length > 0) return
    if (mappingData == null) {
      return
    }
    if (mappingData.length == 0) {
      return
    }
    let total_len = 0
    let wa = 0
    for (let i = 0; i < mappingData['length']; i++) {
      total_len = total_len + mappingData[i]['section']['length']
    }
    if (total_len == 0) {
      return
    }
    for (let i = 0; i < mappingData['length']; i++) {
      wa = wa + (mappingData[i]['section']['length'] / total_len) * (mappingData[i]['covered'] / 100.0)
    }
    const tc = Math.round(wa * 100 * 1e1) / 1e1
    updateLastCoverage(tc)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mappingData])

  const updateLastCoverage = (new_coverage) => {
    if (apiData == null) {
      return
    }
    if (new_coverage == apiData['last_coverage']) {
      return
    }
    const data = { 'api-id': api_id, 'last-coverage': new_coverage }

    if (auth.isLogged()) {
      data['user-id'] = auth.userId
      data['token'] = auth.token
    }

    setTotalCoverage(new_coverage)

    fetch(Constants.API_BASE_URL + Constants.API_MAPPING_API_LAST_COVERAGE_ENDPOINT, {
      method: 'PUT',
      headers: Constants.JSON_HEADER,
      body: JSON.stringify(data)
    })
      .then((response) => {
        if (!Constants.isHttpSuccessStatus(response.status)) {
          console.log(response.statusText)
        }
      })
      .catch((err) => {
        console.log(err.toString())
      })
  }

  return (
    <React.Fragment>
      <PageGroup stickyOnBreakpoint={mappingViewSelectValue === Constants._DV ? undefined : { default: 'top' }} hasShadowBottom>
        <AlertBanner />
        <PageSection variant={PageSectionVariants.light}>
          <Flex>
            <FlexItem align={{ default: 'alignLeft' }}>
              <MappingBreadCrumb api={apiData} />
            </FlexItem>
            <FlexItem align={{ default: 'alignRight' }}></FlexItem>
          </Flex>
        </PageSection>
        <ModalNotification
          modalShowState={modalNotificationShowState}
          setModalShowState={setModalNotificationShowState}
          modalTitle={modalNotificationTitle}
          modalMessage={modalNotificationMessage}
        />
        <MappingPageSection
          mappingData={mappingData}
          unmappingData={unmappingData}
          dynamicViewData={dynamicViewData}
          loadMappingData={loadMappingData}
          mappingViewSelectValue={mappingViewSelectValue}
          setMappingViewSelectValue={setMappingViewSelectValue}
          setMappingViewSelectValueOld={setMappingViewSelectValueOld}
          totalCoverage={totalCoverage}
          api={apiData}
          traceabilityRoots={traceabilityRoots}
          safetyAssertionWorkItems={safetyAssertionWorkItems}
          selectedRootId={selectedRootId}
          setSelectedRootId={setSelectedRootId}
          refreshRoots={refreshRoots}
          setModalNotificationShowState={setModalNotificationShowState}
          setModalNotificationTitle={setModalNotificationTitle}
          setModalNotificationMessage={setModalNotificationMessage}
        />
      </PageGroup>
    </React.Fragment>
  )
}

export { Mapping }
